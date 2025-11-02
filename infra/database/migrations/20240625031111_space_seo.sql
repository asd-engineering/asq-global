-- migrate:up
set search_path to asq,public;

-- space_seo
create table space_seo (
    space_seo_id serial primary key,
    space_id integer not null references "space"(space_id) on delete cascade,
    language varchar(2) not null,  -- nl or en
    h1 text not null,
    h2 text,
    description text,
    meta_title text not null,
    meta_description text,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    unique(space_id, language)
);

alter table "space" drop column if exists space_meta_title;
alter table "space" drop column if exists space_meta_description;

insert into space_seo(space_id, language, h1, h2, description, meta_title, meta_description)
select      s.space_id
,           default_seo.language
,           replace(
                replace(
                    replace(
                        default_seo.h1,
                        '{space_name}',
                        s.internal_name
                    ),
                    '{venue_name}',
                    v.venue_name
                ),
                '{city_name}',
                g.city
            ) as h1
,           default_seo.h2 as h2
,           replace(
                replace(
                    replace(
                        default_seo.description,
                        '{space_name}',
                        s.internal_name
                    ),
                    '{venue_name}',
                    v.venue_name
                ),
                '{city_name}',
                g.city
            ) as description
,           replace(
                replace(
                    replace(
                        default_seo.meta_title,
                        '{space_name}',
                        s.internal_name
                    ),
                    '{venue_name}',
                    v.venue_name
                ),
                '{city_name}',
                g.city
            ) as meta_title
,           replace(
                replace(
                    default_seo.meta_description,
                    '{venue_name}',
                    v.venue_name
                ),
                '{city_name}',
                g.city
            ) as meta_description
from        "space" s
join        venue v on s.venue_id = v.venue_id
join        geo g on v.geo_id = g.geo_id
cross join  (
    values
    (
        'nl',
        '{space_name} bij {venue_name} in {city_name}',
        'Op zoek naar een geweldige vergaderruimte?',
        'Wat dacht je van de vergaderruimte {space_name} bij {venue_name} voor je volgende vergadering in {city_name}',
        'Huur {space_name} bij {venue_name} in {city_name} | ASQ Global',
        'Vergaderen? Trainen? Vieren? Werken? Huur nu deze ruimte bij {venue_name} in {city_name}. Gemakkelijk en snel via ASQ Global!'
    ),
    (
        'en',
        '{space_name} at {venue_name} in {city_name}',
        'Looking for an amazing meeting space?',
        'How about the meeting room {space_name} at {venue_name} for your next meeting in {city_name}',
        'Rent {space_name} at {venue_name} in {city_name} | ASQ Global',
        'Meetings? Training? Celebrate? Work? Rent this space now at {venue_name} in {city_name}. Easily and quickly through ASQ Global!'
    )
) as default_seo(language, h1, h2, description, meta_title, meta_description);

-- space_seo_extra
create table space_seo_extra (
    space_seo_extra_id serial primary key,
    space_id integer not null references "space"(space_id) on delete cascade,
    language varchar(2) not null,  -- nl or en
    title text not null,
    description text not null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    unique(space_id, language, title)
);

insert into space_seo_extra(space_id, language, title, description)
select      s.space_id
,           seo_text.language
,           replace(
                replace(
                    seo_text.title,
                    '{space}',
                    s.internal_name
                ),
                '{venue}',
                v.venue_name
            ) as title
,           replace(
                replace(
                    seo_text.description,
                    '{space}',
                    s.internal_name
                ),
                '{venue}',
                v.venue_name
            ) as description
from        "space" s
join        venue v on s.venue_id = v.venue_id
cross join  (
    values
    ('nl', 'Welkom in {space}: Uitzonderlijke vergaderruimte bij {venue}', 'Ontdek deze ongeëvenaarde vergaderruimte samen met ASQ Global. Deze ruimte is ontworpen voor een verscheidenheid aan professionele bijeenkomsten en biedt de perfecte setting voor productieve vergaderingen, strategische planningssessies en bedrijfspresentaties. Met ultramoderne voorzieningen en een gunstige locatie zorgt {space} voor een naadloze en succesvolle vergaderervaring.'),
    ('nl', 'Organiseer jouw bedrijfsevenementen in het {space}', '{space} bij {venue} is de ideale locatie voor het organiseren van je bedrijfsevenementen. Van grote conferenties tot intieme seminars, deze veelzijdige ruimte kan worden aangepast aan je specifieke behoeften. Uitgerust met geavanceerde technologie en ondersteund door professioneel personeel, is een soepel en gedenkwaardig evenement voor alle aanwezigen gegarandeerd.'),
    ('nl', 'Creatieve ruimte voor workshops en brainstormsessies', 'Voor workshops en brainstormsessies kies je deze inspirerende vergaderruimte in het {venue}. Deze creatieve ruimte stimuleert nieuwe ideeën en innovatie en biedt een dynamische omgeving waar teams kunnen samenwerken en buiten de gebaande paden kunnen denken. Verhoog de creativiteit en productiviteit van je team in onze speciaal ontworpen ruimte.'),
    ('en', 'Welcome in {space}: Exceptional Meeting Room at {venue}', 'Discover this unparalleled meeting room together with ASQ Global. Designed to accommodate a variety of professional gatherings, this room provides the perfect setting for productive meetings, strategic planning sessions, and corporate presentations. With state-of-the-art amenities and a convenient location, {space} ensures a seamless and successful meeting experience.'),
    ('en', 'Host Your Corporate Events at {space}', '{space} at {venue} is the ideal location for hosting your corporate events. From large conferences to intimate seminars, this versatile space can be tailored to suit your specific needs. Equipped with advanced technology and supported by professional staff, a smooth and memorable event for all attendees is guaranteed.'),
    ('en', 'Creative Space for Workshops and Brainstorming Sessions', 'For workshops and brainstorming sessions, choose this inspiring meeting room at {venue}. This creative space stimulates new ideas and innovation, providing a dynamic environment where teams can collaborate and think outside the box. Enhance your team''s creativity and productivity in our specially designed room.')
) as seo_text(language, title, description);

-- space_faq
create table space_faq (
    space_faq_id serial primary key,
    space_id integer not null references "space"(space_id) on delete cascade,
    language varchar(2) not null,  -- nl or en
    question text not null,
    answer text not null,
    ts_created timestamp with time zone default (now()),
    ts_updated timestamp with time zone,
    unique(space_id, language, question)
);

insert into space_faq(space_id, language, question, answer)
select      s.space_id
,           faq.language
,           replace(
                replace(
                    faq.question,
                    '{space}',
                    s.internal_name
                ),
                '{venue}',
                v.venue_name
            ) as question
,           replace(
                replace(
                    faq.answer,
                    '{space}',
                    s.internal_name
                ),
                '{venue}',
                v.venue_name
            ) as answer
from        "space" s
join        venue v on s.venue_id = v.venue_id
cross join  (
    values
    ('nl', 'Welke voorzieningen zijn inbegrepen bij de huur van een 101 vergaderzaal?', 'De {space} vergaderruimte van {venue} kan volledig worden uitgerust met snel internet, audiovisuele apparatuur, comfortabele stoelen en catering. Ons pakket voor het huren van een vergaderruimte zorgt ervoor dat je alles hebt wat nodig is voor een succesvolle en productieve vergadering.'),
    ('nl', 'Is er parkeergelegenheid bij {venue}?', 'Je kunt deze optie altijd aanvinken op de ruimtepagina. De meeste locaties van ASQ Global bieden voldoende parkeergelegenheid voor alle deelnemers. Onze locaties beschikken meestal over beveiligde parkeerfaciliteiten op eigen terrein zodat je gasten gemakkelijk toegang hebben.'),
    ('nl', 'Kan ik de opstelling van de {space} vergaderruimte aanpassen?', 'Absoluut! De {venue} vergaderruimte van {venue} is zeer veelzijdig en kan worden aangepast om aan je specifieke eisen te voldoen. Of je nu een theateropstelling, een directiekameropstelling of een klaslokaalconfiguratie nodig hebt, ons team staat klaar om te helpen bij het creëren van de perfecte lay-out voor jouw evenement.'),
    ('en', 'What amenities are included with the {space} meeting room rental?', 'The {space} meeting room at {venue} can be fully equipped with high-speed internet, audio-visual equipment, comfortable seating, and catering. Our meeting room rental package ensures you have everything needed for a successful and productive meeting.'),
    ('en', 'Is parking available at {venue}?', 'You can always check this option on the space page. Most of the locations at ASQ Global offer ample parking for all attendees. Our locations mostly include secure, on-site parking facilities to ensure easy access for your guests.'),
    ('en', 'Can I customize the setup of the {space} meeting room?', 'Absolutely! The {space} meeting room at {venue} is highly versatile and can be customized to meet your specific requirements. Whether you need a theater-style setup, a boardroom arrangement, or a classroom configuration, our team is ready to assist in creating the perfect layout for your event.')
) as faq(language, question, answer);

create or replace function insert_space_seo()
returns trigger as $$
declare
    _venue_name text;
    _city_name text;
begin
    select      v.venue_name
    ,           g.city
    into        _venue_name
    ,           _city_name
    from        venue v
    join        geo g on v.geo_id = g.geo_id
    where       v.venue_id = NEW.venue_id;

    insert into space_seo(space_id, language, h1, h2, description, meta_title, meta_description)
    select      NEW.space_id
    ,           default_seo.language
    ,           replace(
                    replace(
                        replace(
                            default_seo.h1,
                            '{space_name}',
                            NEW.internal_name
                        ),
                        '{venue_name}',
                        _venue_name
                    ),
                    '{city_name}',
                    _city_name
                ) as h1
    ,           default_seo.h2 as h2
    ,           replace(
                    replace(
                        replace(
                            default_seo.description,
                            '{space_name}',
                            NEW.internal_name
                        ),
                        '{venue_name}',
                        _venue_name
                    ),
                    '{city_name}',
                    _city_name
                ) as h1
    ,           replace(
                    replace(
                        replace(
                            default_seo.meta_title,
                            '{space_name}',
                            NEW.internal_name
                        ),
                        '{venue_name}',
                        _venue_name
                    ),
                    '{city_name}',
                    _city_name
                ) as meta_title
    ,           replace(
                    replace(
                        default_seo.meta_description,
                        '{venue_name}',
                        _venue_name
                    ),
                    '{city_name}',
                    _city_name
                ) as meta_description
    from        (
        values
        (
         'nl',
         '{space_name} bij {venue_name} in {city_name}',
         'Op zoek naar een geweldige vergaderruimte?',
         'Wat dacht je van de vergaderruimte {space_name} bij {venue_name} voor je volgende vergadering in {city_name}',
         'Huur {space_name} bij {venue_name} in {city_name} | ASQ Global',
         'Vergaderen? Trainen? Vieren? Werken? Huur nu deze ruimte bij {venue_name} in {city_name}. Gemakkelijk en snel via ASQ Global!'
        ),
        (
            'en',
            '{space_name} at {venue_name} in {city_name}',
            'Looking for an amazing meeting space?',
            'How about the meeting room {space_name} at {venue_name} for your next meeting in {city_name}',
            'Rent {space_name} at {venue_name} in {city_name} | ASQ Global',
            'Meetings? Training? Celebrate? Work? Rent this space now at {venue_name} in {city_name}. Easily and quickly through ASQ Global!'
        )
    ) as default_seo(language, h1, h2, description, meta_title, meta_description)
    on conflict do nothing;

    insert into space_seo_extra(space_id, language, title, description)
    select      NEW.space_id
    ,           seo_text.language
    ,           replace(
                    replace(
                        seo_text.title,
                        '{space}',
                        NEW.internal_name
                    ),
                    '{venue}',
                    _venue_name
                ) as title
    ,           replace(
                    replace(
                        seo_text.description,
                        '{space}',
                        NEW.internal_name
                    ),
                    '{venue}',
                    _venue_name
                ) as description
    from        (
        values
            ('nl', 'Welkom in {space}: Uitzonderlijke vergaderruimte bij {venue}', 'Ontdek deze ongeëvenaarde vergaderruimte samen met ASQ Global. Deze ruimte is ontworpen voor een verscheidenheid aan professionele bijeenkomsten en biedt de perfecte setting voor productieve vergaderingen, strategische planningssessies en bedrijfspresentaties. Met ultramoderne voorzieningen en een gunstige locatie zorgt {space} voor een naadloze en succesvolle vergaderervaring.'),
            ('nl', 'Organiseer jouw bedrijfsevenementen in het {space}', '{space} bij {venue} is de ideale locatie voor het organiseren van je bedrijfsevenementen. Van grote conferenties tot intieme seminars, deze veelzijdige ruimte kan worden aangepast aan je specifieke behoeften. Uitgerust met geavanceerde technologie en ondersteund door professioneel personeel, is een soepel en gedenkwaardig evenement voor alle aanwezigen gegarandeerd.'),
            ('nl', 'Creatieve ruimte voor workshops en brainstormsessies', 'Voor workshops en brainstormsessies kies je deze inspirerende vergaderruimte in het {venue}. Deze creatieve ruimte stimuleert nieuwe ideeën en innovatie en biedt een dynamische omgeving waar teams kunnen samenwerken en buiten de gebaande paden kunnen denken. Verhoog de creativiteit en productiviteit van je team in onze speciaal ontworpen ruimte.'),
            ('en', 'Welcome in {space}: Exceptional Meeting Room at {venue}', 'Discover this unparalleled meeting room together with ASQ Global. Designed to accommodate a variety of professional gatherings, this room provides the perfect setting for productive meetings, strategic planning sessions, and corporate presentations. With state-of-the-art amenities and a convenient location, {space} ensures a seamless and successful meeting experience.'),
            ('en', 'Host Your Corporate Events at {space}', '{space} at {venue} is the ideal location for hosting your corporate events. From large conferences to intimate seminars, this versatile space can be tailored to suit your specific needs. Equipped with advanced technology and supported by professional staff, a smooth and memorable event for all attendees is guaranteed.'),
            ('en', 'Creative Space for Workshops and Brainstorming Sessions', 'For workshops and brainstorming sessions, choose this inspiring meeting room at {venue}. This creative space stimulates new ideas and innovation, providing a dynamic environment where teams can collaborate and think outside the box. Enhance your team''s creativity and productivity in our specially designed room.')
        ) as seo_text(language, title, description)
    on conflict do nothing;

    insert into space_faq(space_id, language, question, answer)
    select      NEW.space_id
    ,           faq.language
    ,           replace(
                    replace(
                        faq.question,
                        '{space}',
                        NEW.internal_name
                    ),
                    '{venue}',
                    _venue_name
                ) as title
    ,           replace(
                    replace(
                        faq.answer,
                        '{space}',
                        NEW.internal_name
                    ),
                    '{venue}',
                    _venue_name
                ) as description
    from        (
        values
            ('nl', 'Welke voorzieningen zijn inbegrepen bij de huur van een 101 vergaderzaal?', 'De {space} vergaderruimte van {venue} kan volledig worden uitgerust met snel internet, audiovisuele apparatuur, comfortabele stoelen en catering. Ons pakket voor het huren van een vergaderruimte zorgt ervoor dat je alles hebt wat nodig is voor een succesvolle en productieve vergadering.'),
            ('nl', 'Is er parkeergelegenheid bij {venue}?', 'Je kunt deze optie altijd aanvinken op de ruimtepagina. De meeste locaties van ASQ Global bieden voldoende parkeergelegenheid voor alle deelnemers. Onze locaties beschikken meestal over beveiligde parkeerfaciliteiten op eigen terrein zodat je gasten gemakkelijk toegang hebben.'),
            ('nl', 'Kan ik de opstelling van de {space} vergaderruimte aanpassen?', 'Absoluut! De {venue} vergaderruimte van {venue} is zeer veelzijdig en kan worden aangepast om aan je specifieke eisen te voldoen. Of je nu een theateropstelling, een directiekameropstelling of een klaslokaalconfiguratie nodig hebt, ons team staat klaar om te helpen bij het creëren van de perfecte lay-out voor jouw evenement.'),
            ('en', 'What amenities are included with the {space} meeting room rental?', 'The {space} meeting room at {venue} can be fully equipped with high-speed internet, audio-visual equipment, comfortable seating, and catering. Our meeting room rental package ensures you have everything needed for a successful and productive meeting.'),
            ('en', 'Is parking available at {venue}?', 'You can always check this option on the space page. Most of the locations at ASQ Global offer ample parking for all attendees. Our locations mostly include secure, on-site parking facilities to ensure easy access for your guests.'),
            ('en', 'Can I customize the setup of the {space} meeting room?', 'Absolutely! The {space} meeting room at {venue} is highly versatile and can be customized to meet your specific requirements. Whether you need a theater-style setup, a boardroom arrangement, or a classroom configuration, our team is ready to assist in creating the perfect layout for your event.')
        ) as faq(language, question, answer)
    on conflict do nothing;

    return null;
end
$$
language PLPGSQL;

create trigger trigger_insert_space_seo
    after insert on "space"
    for each row
    execute procedure insert_space_seo();

-- migrate:down

drop trigger if exists trigger_insert_space_seo on "space";
drop function if exists insert_space_seo();

drop table if exists space_faq;
drop table if exists space_seo_extra;
drop table if exists space_seo;
