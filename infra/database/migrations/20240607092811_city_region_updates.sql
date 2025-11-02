-- migrate:up
set search_path to asq,public;

-- trigger procedure to insert new seo records when new geo places are added
create or replace function insert_seo_record()
    returns trigger as $$
declare
    _seo_city_id int4;
begin
    -- check if the region is new
    perform 1
    from    geo
    where   region = NEW.region;

    if not found then
        insert into seo_region(
            seo_region_name, seo_region_slug, counter, latitude, longitude, geom
        )
        select  jsonb_build_object('nl', NEW.region, 'en', NEW.region)
        ,       concat('/', slugify(NEW.region))
        ,       0
        ,       NEW.latitude
        ,       NEW.longitude
        ,       NEW.geom
        on conflict do nothing;
    end if;

    -- check if the city is new
    perform 1
    from    geo
    where   city = NEW.city
    and     region = NEW.region;

    if not found then
        with inserted_seo_city as (
            insert into seo_city(
                seo_region_id, seo_city_name, seo_city_slug, counter, latitude, longitude, geom
            )
            select  sr.seo_region_id
            ,       jsonb_build_object('nl', NEW.city, 'en', NEW.city)
            ,       concat('/', slugify(NEW.region), '/', slugify(NEW.city))
            ,       0
            ,       NEW.latitude
            ,       NEW.longitude
            ,       NEW.geom
            from    seo_region sr
            where   sr.seo_region_slug = concat('/', slugify(NEW.region))
            on conflict (seo_city_slug) do update set ts_updated = now()
            returning *
        )
        select seo_city_id from inserted_seo_city into _seo_city_id;
    else
        select  sc.seo_city_id
        into    _seo_city_id
        from    seo_city sc
        join    seo_region sr on sc.seo_region_id = sr.seo_region_id
        where   sc.seo_city_name ->> 'en' = NEW.city
        and     sr.seo_region_name ->> 'en' = NEW.region
        limit   1;
    end if;

    NEW.seo_city_id = _seo_city_id;

    return NEW;
end;
$$
language PLPGSQL;

alter table seo_region drop column if exists is_active;
alter table seo_region drop constraint if exists seo_region_label_id_fkey;
alter table seo_region drop column if exists label_id;

alter table seo_city drop column if exists is_active;
alter table seo_city drop constraint if exists seo_city_label_id_fkey;
alter table seo_city drop column if exists label_id;

-- city_seo
create table city_seo (
    city_seo_id serial primary key,
    city_id integer not null references seo_city(seo_city_id) on delete cascade,
    language varchar(2) not null,  -- nl or en
    h1 text not null,
    h2 text,
    description text,
    meta_title text not null,
    meta_description text,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    unique(city_id, language)
);

insert into city_seo(city_id, language, h1, h2, description, meta_title, meta_description)
select      seo_city.seo_city_id as city_id
,           faq.language
,           replace(faq.h1, '{city}', seo_city.seo_city_name ->> faq.language) as h1
,           replace(faq.h2, '{city}', seo_city.seo_city_name ->> faq.language) as h2
,           replace(faq.description, '{city}', seo_city.seo_city_name ->> faq.language) as description
,           replace(faq.meta_title, '{city}', seo_city.seo_city_name ->> faq.language) as meta_title
,           replace(faq.meta_description, '{city}', seo_city.seo_city_name ->> faq.language) as meta_description
from        seo_city
cross join  (
    values
    (
     'nl',
     'Vergaderruimtes {city}: Boek Vandaag Nog Je Ideale Vergaderruimte',
     'Vind de Perfecte Vergaderruimte in {city} met ASQ Global',
     'Op zoek naar een vergaderruimte in {city}? Bekijk dan eens de mogelijke locaties op ASQ Global. ASQ Global heeft een groot aanbod aan vergaderlocaties door heel Nederland, dus ook bij jou in de buurt! ASQ Global heeft voor iedereen een geschikte vergaderruimte. Ben je opzoek naar een goedkope vergaderruimte, een inspirerende locatie, een grote of juiste kleine vergaderlocatie, een duurzame locatie, een locatie die sociaal maatschappelijk is ingesteld? ASQ Global heeft het allemaal! Er zijn veel opties voor vergaderen in {city}, afhankelijk van jouw specifieke behoeften en het soort vergadering. {city} staat bekend om haar levendige economie en charme, waardoor het de perfecte stad is voor zakelijke bijeenkomsten. Via ASQ Global worden locaties verhuurd met alle gemakken van dien, de nieuwste technologie, warme koffie en thee en het snelste internet.',
     'Vergaderruimtes {city} | ASQ Global',
     'Ontdek de beste vergaderruimtes en evenementenlocaties in {city}. Huur je perfecte locatie voor vergaderingen, workshops, trouwfeesten en meer. Inspirerende en unieke locaties in {city} voor elk evenement.'
    ),
    (
        'en',
        'Meeting Rooms {city}: Book Your Ideal Meeting Space Today',
        'Find the Perfect Meeting Space in {city} with ASQ Global!',
        'Looking for a meeting space in {city}? Then take a look at the possible locations on ASQ Global. ASQ Global has a wide range of meeting locations throughout the Netherlands, so also in your area! ASQ Global has a suitable meeting room for everyone. Are you looking for a cheap meeting room, an inspiring location, a large or right small meeting location, a sustainable location, a location that is socially minded? ASQ Global has it all! There are many options for meetings in {city}, depending on your specific needs and the type of meeting. {city} is known for its vibrant economy and its charm, making it the perfect city for business meetings. Through ASQ Global, locations are rented with all the conveniences, the latest technology, hot coffee and tea and the fastest internet.',
        'Meeting rooms {city} | ASQ Global',
        'Discover the best meeting rooms and event venues in {city}. Rent your perfect venue for meetings, workshops, wedding parties and more. Inspiring and unique venues in {city} for any event.'
    )
) as faq(language, h1, h2, description, meta_title, meta_description);

alter table seo_city drop column if exists seo_city_description;
alter table seo_city drop column if exists seo_city_secondary_description_title;
alter table seo_city drop column if exists seo_city_secondary_description;

-- city_faq
create table city_faq (
    city_faq_id serial primary key,
    city_id integer not null references seo_city(seo_city_id) on delete cascade,
    language varchar(2) not null,  -- nl or en
    question text not null,
    answer text not null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    unique(city_id, language, question)
);

insert into city_faq(city_id, language, question, answer)
select      seo_city.seo_city_id as city_id
,           faq.language
,           replace(faq.question, '{city}', seo_city.seo_city_name ->> faq.language) as question
,           replace(faq.answer, '{city}', seo_city.seo_city_name ->> faq.language) as answer
from        seo_city
cross join  (
    values
    ('nl', 'Wat zijn de beste vergaderruimtes in {city}?', 'ASQ Global biedt een breed scala aan vergaderruimtes in {city}. Onze locaties zijn perfect voor vergaderingen, workshops en andere bijeenkomsten.'),
    ('nl', 'Hoe kan ik een vergaderruimte huren in {city}?', 'Je kunt eenvoudig een vergaderruimte huren in {city} via onze website. Kies de gewenste locatie, datum en tijd, en boek direct online.'),
    ('nl', 'Welke evenementenlocaties biedt ASQ Global in {city}?', 'ASQ Global biedt diverse evenementenlocaties in {city}, variërend van trouwlocaties en bedrijfsfeestlocaties tot conferentielocaties en private dining ruimtes.'),
    ('nl', 'Zijn er unieke en inspirerende locaties in {city} beschikbaar?', 'Ja, ASQ Global heeft een selectie van unieke en inspirerende locaties in {city}, perfect voor creatieve bijeenkomsten, workshops en brainstormsessies.'),
    ('nl', 'Kan ik een trouwlocatie huren in {city} via ASQ Global?', 'Absoluut, ASQ Global biedt prachtige trouwlocaties in {city} die je speciale dag onvergetelijk zullen maken. Bezoek onze website om de mogelijkheden te ontdekken.'),
    ('en', 'What are the best meeting rooms in {city}?', 'ASQ Global offers a wide range of meeting rooms in {city}. Our venues are perfect for meetings, workshops, and other gatherings.'),
    ('en', 'How can I rent a meeting room in {city}?', 'You can easily rent a meeting room in {city} via our website. Select the desired location, date, and time, and book directly online.'),
    ('en', 'What event venues does ASQ Global offer in {city}?', 'ASQ Global offers various event venues in {city}, ranging from wedding venues and corporate party venues to conference venues and private dining spaces.'),
    ('en', 'Are there unique and inspiring venues available in {city}?', 'Yes, ASQ Global has a selection of unique and inspiring venues in {city}, perfect for creative gatherings, workshops, and brainstorming sessions.'),
    ('en', 'Can I rent a wedding venue in {city} through ASQ Global?', 'Absolutely, ASQ Global offers beautiful wedding venues in {city} that will make your special day unforgettable. Visit our website to explore the options.')
) as faq(language, question, answer);

-- city_seo_extra
create table city_seo_extra (
    city_seo_extra_id serial primary key,
    city_id integer not null references seo_city(seo_city_id) on delete cascade,
    language varchar(2) not null,  -- nl or en
    title text not null,
    description text not null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    unique(city_id, language, title)
);

insert into city_seo_extra(city_id, language, title, description)
select      seo_city.seo_city_id as city_id
,           faq.language
,           replace(faq.title, '{city}', seo_city.seo_city_name ->> faq.language) as title
,           replace(faq.description, '{city}', seo_city.seo_city_name ->> faq.language) as description
from        seo_city
cross join  (
    values
    ('nl', 'Welkom bij ASQ Global: De Beste Vergaderruimtes {city}', 'Welkom bij ASQ Global, dé plek voor het vinden van de beste vergaderruimtes en evenementenlocaties in {city}. Of je nu op zoek bent naar een vergaderruimte huren in de stad centrum of ergens anders in de stad, wij hebben een breed scala aan locaties die aan al je behoeften voldoen.'),
    ('nl', 'Unieke en Inspirerende Vergaderruimtes {city}', 'Onze unieke en inspirerende locaties in {city} zijn perfect voor vergaderingen, workshops, trouwfeesten, bedrijfsfeesten en andere evenementen. Huur een vergaderruimte in {city} en geniet van een professionele en comfortabele omgeving. Onze vergaderruimtes in {city} zijn uitgerust met moderne voorzieningen om je bijeenkomst soepel en productief te laten verlopen.'),
    ('nl', 'Diverse Evenementenlocaties {city}', 'Van kleine vergaderruimtes in {city} voor intieme bijeenkomsten tot grote evenementenlocaties in {city} voor conferenties en gala''s, wij hebben de perfecte locatie voor je. Onze evenementenlocaties in {city} zijn veelzijdig en aanpasbaar aan jouw specifieke wensen.'),
    ('nl', 'Workshop- en Brainstormruimtes {city}', 'Voor workshops en brainstormsessies kun je kiezen uit onze inspirerende vergaderruimtes in {city}. Deze creatieve ruimtes stimuleren nieuwe ideeën en innovatie. Bovendien bieden we locatieverhuur in {city} voor personeelsfeesten, conferenties en private dining evenementen.'),
    ('nl', 'Locatieverhuur in {city}', 'Kortom, voor alle soorten vergaderingen en evenementen biedt ASQ Global de ideale vergader- en evenementenlocaties in {city}. Bezoek onze website en ontdek de vele mogelijkheden voor locatieverhuur in {city}.'),
    ('en', 'Welcome to ASQ Global: The Best Meeting Rooms {city}', 'Welcome to ASQ Global, the place to find the best meeting rooms and event venues in {city}. Whether you''re looking to rent a meeting space in a center or anywhere else in the city, we have a wide range of venues to suit all your needs.'),
    ('en', 'Unique and Inspiring Meeting Venues {city}', 'Our unique and inspiring venues in {city} are perfect for meetings, workshops, weddings, corporate functions and other events. Rent a meeting room in {city} and enjoy a professional and comfortable environment. Our meeting rooms in {city} are equipped with modern amenities to make your meeting run smoothly and productively.'),
    ('en', 'Various Event Venues {city}', 'From small meeting rooms in {city} for intimate gatherings to large event venues in {city} for conferences and galas, we have the perfect location for you. Our event venues in {city} are versatile and adaptable to your specific needs.'),
    ('en', 'Workshop and brainstorming rooms {city}', 'For workshops and brainstorming sessions, choose from our inspiring meeting rooms in {city}. These creative spaces stimulate new ideas and innovation. In addition, we offer venue rentals in {city} for staff parties, conferences and private dining events.'),
    ('en', 'Venue rental in {city}', 'In short, for all types of meetings and events, ASQ Global offers the ideal meeting and event venues in {city}. Visit our website and discover the many possibilities for venue rental in {city}.')
) as faq(language, title, description);

create or replace function insert_city_seo()
returns trigger as $$
begin
    insert into city_seo(city_id, language, h1, h2, description, meta_title, meta_description)
    select      NEW.seo_city_id as city_id
    ,           faq.language
    ,           replace(faq.h1, '{city}', NEW.seo_city_name ->> faq.language) as h1
    ,           replace(faq.h2, '{city}', NEW.seo_city_name ->> faq.language) as h2
    ,           replace(faq.description, '{city}', NEW.seo_city_name ->> faq.language) as description
    ,           replace(faq.meta_title, '{city}', NEW.seo_city_name ->> faq.language) as meta_title
    ,           replace(faq.meta_description, '{city}', NEW.seo_city_name ->> faq.language) as meta_description
    from        (
        values
        (
         'nl',
         'Vergaderruimtes {city}: Boek Vandaag Nog Je Ideale Vergaderruimte',
         '<b>Vind de Perfecte Vergaderruimte in {city} met ASQ Global</b>',
         'Op zoek naar een vergaderruimte in {city}? Bekijk dan eens de mogelijke locaties op ASQ Global. ASQ Global heeft een groot aanbod aan vergaderlocaties door heel Nederland, dus ook bij jou in de buurt! ASQ Global heeft voor iedereen een geschikte vergaderruimte. Ben je opzoek naar een goedkope vergaderruimte, een inspirerende locatie, een grote of juiste kleine vergaderlocatie, een duurzame locatie, een locatie die sociaal maatschappelijk is ingesteld? ASQ Global heeft het allemaal! Er zijn veel opties voor vergaderen in {city}, afhankelijk van jouw specifieke behoeften en het soort vergadering. {city} staat bekend om haar levendige economie en charme, waardoor het de perfecte stad is voor zakelijke bijeenkomsten. Via ASQ Global worden locaties verhuurd met alle gemakken van dien, de nieuwste technologie, warme koffie en thee en het snelste internet.',
         'Vergaderruimtes {city} | ASQ Global',
         'Ontdek de beste vergaderruimtes en evenementenlocaties in {city}. Huur je perfecte locatie voor vergaderingen, workshops, trouwfeesten en meer. Inspirerende en unieke locaties in {city} voor elk evenement.'
        ),
        (
            'en',
            'Meeting Rooms {city}: Book Your Ideal Meeting Space Today',
            '<b>Find the Perfect Meeting Space in {city} with ASQ Global</b>',
            'Looking for a meeting space in {city}? Then take a look at the possible locations on ASQ Global. ASQ Global has a wide range of meeting locations throughout the Netherlands, so also in your area! ASQ Global has a suitable meeting room for everyone. Are you looking for a cheap meeting room, an inspiring location, a large or right small meeting location, a sustainable location, a location that is socially minded? ASQ Global has it all! There are many options for meetings in {city}, depending on your specific needs and the type of meeting. {city} is known for its vibrant economy and its charm, making it the perfect city for business meetings. Through ASQ Global, locations are rented with all the conveniences, the latest technology, hot coffee and tea and the fastest internet.',
            'Meeting rooms {city} | ASQ Global',
            'Discover the best meeting rooms and event venues in {city}. Rent your perfect venue for meetings, workshops, wedding parties and more. Inspiring and unique venues in {city} for any event.'
        )
    ) as faq(language, h1, h2, description, meta_title, meta_description)
    on conflict do nothing;

    insert into city_faq(city_id, language, question, answer)
    select      NEW.seo_city_id as city_id
    ,           faq.language
    ,           replace(faq.question, '{city}', NEW.seo_city_name ->> faq.language) as question
    ,           replace(faq.answer, '{city}', NEW.seo_city_name ->> faq.language) as answer
    from        (
        values
        ('nl', 'Wat zijn de beste vergaderruimtes in {city}?', 'ASQ Global biedt een breed scala aan vergaderruimtes in {city}. Onze locaties zijn perfect voor vergaderingen, workshops en andere bijeenkomsten.'),
        ('nl', 'Hoe kan ik een vergaderruimte in {city} huren?', 'Je kunt eenvoudig een vergaderruimte in {city} huren via onze website. Selecteer de gewenste locatie, datum en tijd, en boek direct online.'),
        ('nl', 'Welke vergaderruimtes biedt ASQ Global in {city}?', 'ASQ Global biedt diverse vergaderruimtes in {city}, variërend van kleine vergaderruimtes tot grote vergaderlocaties.'),
        ('nl', 'Zijn er inspirerende vergaderruimtes beschikbaar in {city}?', 'Ja, ASQ Global heeft een selectie van inspirerende vergaderruimtes in {city} die geschikt zijn voor elke zakelijke bijeenkomst. Bezoek onze website voor meer informatie.'),
        ('nl', 'Kan ik een betaalbare vergaderruimte in {city} vinden?', 'Absoluut, ASQ Global biedt meerdere betaalbare vergaderruimtes in {city} die gemakkelijk bereikbaar zijn en voorzien van moderne faciliteiten.'),
        ('en', 'What are the best meeting rooms in {city}?', 'ASQ Global offers a wide range of meeting rooms in {city}. Our venues are perfect for meetings, workshops, and other gatherings.'),
        ('en', 'How can I rent a meeting room in {city}?', 'You can easily rent a meeting room in {city} through our website. Select your desired location, date and time, and book directly online.'),
        ('en', 'What meeting rooms does ASQ Global offer in {city}?', 'ASQ Global offers several meeting spaces in {city}, ranging from small meeting rooms to large meeting venues.'),
        ('en', 'Are there any inspiring meeting rooms available in {city}?', 'Yes, ASQ Global has a selection of inspiring meeting rooms in {city} suitable for any business meeting. Visit our website for more information.'),
        ('en', 'Can I find affordable meeting space in {city}?', 'Absolutely, ASQ Global offers several affordable meeting spaces in {city} that are easily accessible and equipped with modern facilities.')
    ) as faq(language, question, answer)
    on conflict do nothing;

    insert into city_seo_extra(city_id, language, title, description)
    select      NEW.seo_city_id as city_id
    ,           faq.language
    ,           replace(faq.title, '{city}', NEW.seo_city_name ->> faq.language) as title
    ,           replace(faq.description, '{city}', NEW.seo_city_name ->> faq.language) as description
    from        (
        values
        ('nl', 'Vind de Perfecte Vergaderruimte in {city} met ASQ Global', 'Op zoek naar <a class="link" href="https://asq.nl">vergaderruimtes</a> in {city}? Bekijk dan eens de diverse locaties op ASQ Global. ASQ Global biedt een breed scala aan vergaderlocaties door heel Nederland, dus ook bij jou in de buurt! Of je nu een goedkope vergaderruimte, een inspirerende locatie, een grote of juist kleine vergaderlocatie, een duurzame locatie of een locatie die sociaal maatschappelijk is ingesteld zoekt, ASQ Global heeft het allemaal.'),
        ('nl', 'Inspirerende Vergaderruimtes {city}', 'Onze <a class="link" href="https://asq.nl/locations">vergaderruimtes {city}</a> zijn perfect voor elke zakelijke bijeenkomst. Van grote vergaderruimtes tot kleine, intieme ruimtes, wij bieden een verscheidenheid aan vergaderlocaties in {city}. Vergaderen in {city} wordt een inspirerende ervaring dankzij onze moderne faciliteiten en professionele omgeving.'),
        ('nl', 'Betaalbare Vergaderruimte {city} Huren', 'Bij ASQ Global vind je niet alleen hoogwaardige, maar ook betaalbare vergaderruimtes {city}. Of je nu op zoek bent naar een grote vergaderruimte of een kleine, intieme setting, wij bieden opties voor elk budget. Onze vergaderruimtes {city} zijn perfect voor trainingen, workshops en andere zakelijke evenementen.'),
        ('nl', 'Bijzondere Vergaderruimtes {city}', 'Voor een unieke vergader ervaring kunt u terecht bij onze bijzondere vergaderruimtes {city}. Deze inspirerende locaties bieden een unieke sfeer en zijn uitgerust met alle benodigde faciliteiten. Onze vergaderruimtes {city} bieden moderne voorzieningen zoals breedbandinternet, presentatieschermen en comfortabele stoelen, zodat je optimaal kunt vergaderen.'),
        ('nl', 'Vergaderen in {city}: Centraal en Bereikbaar', '{city} is een stad met een rijke geschiedenis en tal van vergaderruimtes. Of je nu een vergaderruimte in het centrum van {city} zoekt of een vergaderlocatie aan de rand van de stad, wij hebben de perfecte ruimte voor je. Onze vergaderruimtes {city} zijn ideaal gelegen en bieden gemakkelijke toegang tot alle belangrijke bezienswaardigheden en voorzieningen.'),
        ('en', 'Find the Perfect Meeting Room in {city} with ASQ Global', 'Looking for <a class="link" href="https://asq.nl/en">meeting spaces</a> in {city}? Then check out the various locations on ASQ Global. ASQ Global offers a wide range of meeting venues throughout the Netherlands, including in your area! Whether you are looking for an inexpensive meeting room, an inspiring location, a large or small meeting location, a sustainable location or a location that has a social focus, ASQ Global has it all.'),
        ('en', 'Inspiring meeting rooms {city}', 'Our <a class="link" href="https://asq.nl/en/locations">meeting rooms {city}</a> are perfect for any business meeting. From large meeting rooms to small, intimate spaces, we offer a variety of meeting venues in {city}. Meeting in {city} will be an inspiring experience thanks to our modern facilities and professional environment.'),
        ('en', 'Rent affordable meeting room {city}', 'At ASQ Global you will find not only high-quality, but also affordable meeting rooms {city}. Whether you''re looking for a large meeting space or a small, intimate setting, we offer options for every budget. Our meeting rooms {city} are perfect for trainings, workshops and other business events.'),
        ('en', 'Special Meeting Rooms {city}', 'For a unique meeting experience, visit our special meeting rooms {city}. These inspiring locations offer a unique atmosphere and are equipped with all the necessary facilities. Our meeting rooms {city} offer modern amenities such as broadband internet, presentation screens and comfortable chairs so you can have the best possible meeting.'),
        ('en', 'Meetings in {city}: Central and Accessible', '{city} is a city with a rich history and plenty of meeting spaces. Whether you are looking for a meeting space in the center of {city} or a meeting location on the outskirts of the city, we have the perfect space for you. Our {city} meeting spaces are ideally located and offer easy access to all major attractions and amenities.')
    ) as faq(language, title, description)
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_insert_city_seo
    after insert on seo_city
    for each row
    execute procedure insert_city_seo();

-- migrate:down

drop trigger if exists trigger_insert_city_seo on seo_city;

drop function insert_city_seo;

drop table if exists city_seo_extra;
drop table if exists city_faq;
drop table if exists city_seo;

alter table seo_city add column if not exists label_id integer;
alter table seo_city add constraint seo_city_label_id_fkey foreign key (label_id) references label(label_id) on delete cascade;
alter table seo_city add column if not exists is_active boolean default false;

alter table seo_region add column if not exists label_id integer;
alter table seo_region add constraint seo_region_label_id_fkey foreign key (label_id) references label(label_id) on delete cascade;
alter table seo_region add column if not exists is_active boolean default false;

-- trigger procedure to insert new seo records when new geo places are added
create or replace function insert_seo_record()
    returns trigger as $$
declare
    _seo_city_id int4;
begin
    -- check if the region is new
    perform 1
    from    geo
    where   region = NEW.region;

    if not found then
        insert into seo_region(
            seo_region_name, seo_region_slug, counter, label_id, latitude, longitude, geom
        )
        select  jsonb_build_object('nl', NEW.region, 'en', NEW.region)
        ,       concat('/', slugify(NEW.region))
        ,       0
        ,       1
        ,       NEW.latitude
        ,       NEW.longitude
        ,       NEW.geom
        on conflict do nothing;
    end if;

    -- check if the city is new
    perform 1
    from    geo
    where   city = NEW.city
    and     region = NEW.region;

    if not found then
        with inserted_seo_city as (
            insert into seo_city(
                seo_region_id, seo_city_name, seo_city_slug, counter, label_id, latitude, longitude, geom,
                seo_city_description, seo_city_secondary_description_title, seo_city_secondary_description
            )
            select  sr.seo_region_id
            ,       jsonb_build_object('nl', NEW.city, 'en', NEW.city)
            ,       concat('/', slugify(NEW.region), '/', slugify(NEW.city))
            ,       0
            ,       1
            ,       NEW.latitude
            ,       NEW.longitude
            ,       NEW.geom
            ,       jsonb_build_object('nl', null, 'en', null)
            ,       jsonb_build_object('nl', null, 'en', null)
            ,       jsonb_build_object('nl', null, 'en', null)
            from    seo_region sr
            where   sr.seo_region_slug = concat('/', slugify(NEW.region))
            on conflict (seo_city_slug) do update set ts_updated = now()
            returning *
        )
        select seo_city_id from inserted_seo_city into _seo_city_id;
    else
        select  sc.seo_city_id
        into    _seo_city_id
        from    seo_city sc
        join    seo_region sr on sc.seo_region_id = sr.seo_region_id
        where   sc.seo_city_name ->> 'en' = NEW.city
        and     sr.seo_region_name ->> 'en' = NEW.region
        limit   1;
    end if;

    NEW.seo_city_id = _seo_city_id;

    return NEW;
end;
$$
language PLPGSQL;
