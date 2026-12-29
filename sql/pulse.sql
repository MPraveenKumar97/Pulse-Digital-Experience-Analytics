-- Each CrUX date ends a 28-day window. Sample every fourth week going back from the snapshot.
create view readings as select * from read_parquet('data/measurements.parquet');
create table field as
select id,site,stamp::date as ending,device,
 max(reading) filter(metric='LCP') as lcp,
 max(reading) filter(metric='INP') as inp,
 max(reading) filter(metric='CLS') as cls,
 greatest(lcp/4000,inp/500,cls/0.25) as severity,
 case when lcp/4000=severity then 'LCP' when inp/500=severity then 'INP' else 'CLS' end as driver,
 (severity>1)::int as poor, (lcp<=2500 and inp<=200 and cls<=0.1)::int as passing
from readings where scope='page'
group by all having count(distinct metric) filter(metric in ('INP','LCP','CLS'))=3;

create table panel as select * from field where (date '2026-12-19'-ending)%28=0;
-- Only inputs available by the end of each observation window enter the ranking.
create table ranked as
with features as (
 select f.*,p.severity as previous,q.severity as earlier, f.severity-p.severity as change,
 (f.severity+p.severity+q.severity)/3 as sustained
 from panel f join panel p on f.id=p.id and f.device=p.device and p.ending=f.ending-28
 join panel q on f.id=q.id and f.device=q.device and q.ending=f.ending-56
), scores as (
 select * from (select *,lcp as slow,severity as current_score from features) unpivot(score for rule in (slow as 'Slowest',change as 'Deterioration',sustained as 'Persistent',current_score as 'Severity'))
)
select *,row_number() over(partition by ending,device,rule order by score desc,id) as position
from scores;
-- A fixed-capacity alternative reserves two slots for emerging risks.
insert into ranked
with candidates as (
 select *, row_number() over(partition by device,ending order by
   case when position<=8 then 0 when poor=0 then 1 else 2 end,
   case when position<=8 then -score else previous-severity end,id) as mix_order
 from ranked where rule='Severity'
)
select * exclude(rule,score,position,mix_order),'Mixed',11-mix_order,mix_order from candidates;
-- Freeze the list first. Missing follow-up stays unknown. No replacement picks.
create table review as
select r.*,n.poor as outcome,n.driver as next_driver
from ranked r left join panel n on n.id=r.id and n.device=r.device and n.ending=r.ending+28;
create table benchmark as
select ending,device,rule,count(*) as eligible,sum(outcome) as available_poor,
 count(outcome) as observed,count(*) filter(position<=10) as selected,
 count(outcome) filter(position<=10) as evaluated,sum(outcome) filter(position<=10) as hits
from review where ending<date '2026-12-19' group by all;

-- Separate lab check. Require 7 corrected runs in the same 28 days, one median per page and device.
create table diagnostics as
with lab as (
 select p.id,p.site,p.ending,p.device,p.lcp,count(*) as runs,median(m.reading) as lab_lcp
 from panel p join readings m on p.id=m.id and p.device=m.device
 and m.stamp::date between p.ending-27 and p.ending
 where m.scope='corrected' and m.metric='LCP' group by all having count(*)>=7
)
select *,case when lab_lcp>4000 and lcp>4000 then 'Both poor'
 when lab_lcp>4000 then 'Lab only' when lcp>4000 then 'Field only' else 'Neither poor' end as result from lab;
