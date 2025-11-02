-- Inserts `configuration_label` records

insert into configuration_label(:values__names)
values      :values
on conflict (configuration_id, label_id)
do          update set
            ts_updated = now()
returning   configuration_id, label_id;
