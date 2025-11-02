-- migrate:up

-- booking_history
create table booking_history (
    booking_history_id serial primary key,
    booking_id int not null,
    booking_status bookingstatuses not null,
    order_status orderstatuses not null,
    order_state orderstates not null,
    ts_created timestamp with time zone default now(),
    constraint booking_history_booking_id_fkey foreign key(booking_id) references booking(booking_id) on delete cascade,
    constraint idx_booking_history_state unique(booking_id, booking_status, order_status, order_state)
);

create or replace function update_booking_history()
    returns trigger
    as $$
begin

    if TG_TABLE_NAME = 'booking' then
        insert into booking_history(booking_id, booking_status, order_status, order_state)
        select  NEW.booking_id
        ,       NEW.booking_status
        ,       o.order_status
        ,       o.order_state
        from    booking b
        join    "order" o on b.booking_id = o.booking_id
        where   b.booking_id = NEW.booking_id
        on conflict on constraint idx_booking_history_state do nothing;
    elseif TG_TABLE_NAME = 'order' then
        insert into booking_history(booking_id, booking_status, order_status, order_state)
        select  b.booking_id
        ,       b.booking_status
        ,       NEW.order_status
        ,       NEW.order_state
        from    "order" o
        join    booking b on b.booking_id = o.booking_id
        where   o.order_id = NEW.order_id
        on conflict on constraint idx_booking_history_state do nothing;
    end if;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_booking_history_updated
    after insert or update of booking_status on booking
    for each row
    execute procedure update_booking_history();

create trigger trigger_order_history_updated
    after insert or update of order_status, order_state on "order"
    for each row
    execute procedure update_booking_history();

-- migrate:down

drop trigger if exists trigger_booking_history_updated on booking;
drop trigger if exists trigger_order_history_updated on "order";
drop function if exists update_booking_history();

drop table if exists booking_history;
