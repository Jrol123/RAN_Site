CREATE SCHEMA IF NOT EXISTS schema_public;

CREATE  TABLE schema_public.authors ( 
	id_object            integer  NOT NULL  ,
	idx                  integer  NOT NULL  ,
	id_employee          integer  NOT NULL  ,
	department_at_moment integer  NOT NULL  ,
	affiliation          integer DEFAULT 1 NOT NULL  ,
	"role"               varchar(20)    ,
	CONSTRAINT pk_author PRIMARY KEY ( id_object, idx ),
	CONSTRAINT unq_author_id UNIQUE ( id_object ) 
 );

CREATE INDEX idx_author ON schema_public.authors  ( idx );

CREATE  TABLE schema_public."formulas(json)" ( 
	id                   integer  NOT NULL  ,
	CONSTRAINT "pk_formulas(json)" PRIMARY KEY ( id )
 );

CREATE  TABLE schema_public.grants ( 
	id                   integer  NOT NULL  ,
	organization_exec    varchar(100)  NOT NULL  ,
	organization_giver   varchar(100)  NOT NULL  ,
	index_grant          uint2  NOT NULL  ,
	grant_term           date  NOT NULL  ,
	"role"               varchar(20)  NOT NULL  ,
	url                  varchar(255)    ,
	CONSTRAINT pk_grants PRIMARY KEY ( id )
 );

ALTER TABLE schema_public.grants ADD CONSTRAINT role_check CHECK ( role in ('Исполнитель', 'Руководитель') );

CREATE  TABLE schema_public.object_authors ( 
	id                   integer  NOT NULL  ,
	authors_id           integer  NOT NULL  ,
	CONSTRAINT pk_object_authors PRIMARY KEY ( id )
 );

ALTER TABLE schema_public.object_authors ADD CONSTRAINT cns_object_authors CHECK ( object_type in ('publication', 'presentation') );

CREATE UNIQUE INDEX unq_object_authors_id ON schema_public.object_authors ( id );

CREATE  TABLE schema_public.organizational_work ( 
	id                   integer  NOT NULL  ,
	authors_id           integer  NOT NULL  ,
	format               varchar(100)  NOT NULL  ,
	city                 varchar(100)  NOT NULL  ,
	dates                daterange  NOT NULL  ,
	approx_count_participants uint2  NOT NULL  ,
	status               varchar(100)  NOT NULL  ,
	category             varchar(100)  NOT NULL  ,
	work_type            varchar(100)  NOT NULL  ,
	CONSTRAINT pk_organizational_work PRIMARY KEY ( id )
 );

ALTER TABLE schema_public.organizational_work ADD CONSTRAINT format_check CHECK ( format in ('Очный', 'Онлайн', 'Смешанный') );

ALTER TABLE schema_public.organizational_work ADD CONSTRAINT status_check CHECK ( status in ('Международная', 'Всероссийская', 'Региональная') );

ALTER TABLE schema_public.organizational_work ADD CONSTRAINT category_check CHECK ( work_type in ('Научная', 'Учебная', 'Научно-просветительская') );

ALTER TABLE schema_public.organizational_work ADD CONSTRAINT work_type_check_scientific CHECK ( work_type in ('Конференция', 'Семинар') ) WHERE ( category in ('Научная') );

ALTER TABLE schema_public.organizational_work ADD CONSTRAINT work_type_check_educational CHECK ( work_type in ('Курс лекция', 'Цикл семинаров') ) WHERE ( category in ('Учебная') );

ALTER TABLE schema_public.organizational_work ADD CONSTRAINT "work_type_check_sci-edu" CHECK ( work_type in ('Лекция', 'Лекторий', 'Выставка') ) WHERE ( category in ('Научно-просветительская') );

CREATE  TABLE schema_public.publications ( 
	id                   integer  NOT NULL  ,
	authors_id           integer  NOT NULL  ,
	grant_id             integer    ,
	total_affiliation    integer  NOT NULL  ,
	foreign_work         varchar[]    ,
	count_foreign_work   integer DEFAULT 0 NOT NULL  ,
	udc                  varchar(100)    ,
	annotation           text    ,
	year_publication     uint2  NOT NULL  ,
	quarter_publication  uint1  NOT NULL  ,
	volume_printed_sheets uint1    ,
	publication_type     varchar(20)  NOT NULL  ,
	CONSTRAINT pk_publications PRIMARY KEY ( id )
 );

ALTER TABLE schema_public.publications ADD CONSTRAINT cns_publications CHECK ( publication_type IN ('article', 'monograph', 'collection', 'research_report') );

CREATE  TABLE schema_public.reviews ( 
	id                   integer  NOT NULL  ,
	authors_id           integer  NOT NULL  ,
	"year"               uint2  NOT NULL  ,
	CONSTRAINT pk_reviews PRIMARY KEY ( id )
 );

CREATE  TABLE schema_public.scientific_guidance ( 
	id                   integer  NOT NULL  ,
	authors_id           integer  NOT NULL  ,
	work_type            varchar(100)  NOT NULL  ,
	first_name           varchar(100)  NOT NULL  ,
	second_name          varchar(100)  NOT NULL  ,
	last_name            varchar(100)  NOT NULL  ,
	year_start           uint2  NOT NULL  ,
	defence_date         date    ,
	CONSTRAINT pk_scientific_guidance PRIMARY KEY ( id )
 );

ALTER TABLE schema_public.scientific_guidance ADD CONSTRAINT work_type_check CHECK ( work_type in ('Кандидатская', 'Докторская') );

CREATE  TABLE schema_public.scientific_work ( 
	review_id            integer  NOT NULL  ,
	authors              varchar(255)    ,
	journal              varchar(255)    ,
	CONSTRAINT pk_scientific_work PRIMARY KEY ( review_id )
 );

ALTER TABLE schema_public.scientific_work ADD CONSTRAINT both_null CHECK ( authors IS NOT NULL or journal IS NOT NULL );

CREATE  TABLE schema_public.teaching_activities ( 
	id                   integer  NOT NULL  ,
	authors_id           integer  NOT NULL  ,
	course_name          varchar(255)  NOT NULL  ,
	count_hours          uint2  NOT NULL  ,
	auditory             varchar(255)  NOT NULL  ,
	quartet              uint1  NOT NULL  ,
	activity_type        varchar(127)  NOT NULL  ,
	is_inner             boolean  NOT NULL  ,
	organization         varchar(100)    ,
	CONSTRAINT pk_teaching_activities PRIMARY KEY ( id )
 );

ALTER TABLE schema_public.teaching_activities ADD CONSTRAINT auditory_check CHECK ( auditory in ('Студенты', 'Аспиранты') );

ALTER TABLE schema_public.teaching_activities ADD CONSTRAINT activity_type_check CHECK ( activity_type in ('Учебная', 'Научно-просветительская') );

CREATE  TABLE schema_public.articles ( 
	publication_id       integer  NOT NULL  ,
	journal_name         varchar(255)  NOT NULL  ,
	issue_number         uint1  NOT NULL  ,
	pages                uint2  NOT NULL  ,
	doi                  varchar(100)    ,
	type_journal         varchar(20)    ,
	CONSTRAINT pk_articles PRIMARY KEY ( publication_id )
 );

CREATE  TABLE schema_public.collection ( 
	publication_id       integer  NOT NULL  ,
	name_object          varchar(100)  NOT NULL  ,
	name_conference      varchar(100)  NOT NULL  ,
	count_pages          integer  NOT NULL  ,
	authors_pages        int4range  NOT NULL  ,
	annotation           text    ,
	url                  varchar(255)    ,
	CONSTRAINT pk_collection_of_reps_articles PRIMARY KEY ( publication_id )
 );

CREATE  TABLE schema_public.conference_presentations ( 
	id                   integer  NOT NULL  ,
	authors_id           integer  NOT NULL  ,
	conference_name      varchar(255)  NOT NULL  ,
	place                varchar(255)  NOT NULL  ,
	dates                daterange  NOT NULL  ,
	format_evet          varchar(20)  NOT NULL  ,
	format_participation varchar(20)  NOT NULL  ,
	publication_type     varchar(20)  NOT NULL  ,
	status               varchar(20)    ,
	approx_count_participants uint2    ,
	url                  varchar(255)    ,
	CONSTRAINT pk_conference_presentations PRIMARY KEY ( id )
 );

ALTER TABLE schema_public.conference_presentations ADD CONSTRAINT cns_conference_presentations CHECK ( status in ('Международная', 'Всероссийская', 'Региональная') );

ALTER TABLE schema_public.conference_presentations ADD CONSTRAINT cns_conference_presentations_0 CHECK ( format_event in ('Очный', 'Онлайн') );

ALTER TABLE schema_public.conference_presentations ADD CONSTRAINT cns_conference_presentations_1 CHECK ( format_participation in ('Очный', 'Онлайн', 'Стендовый') );

ALTER TABLE schema_public.conference_presentations ADD CONSTRAINT cns_conference_presentations_2 CHECK ( publication_type in ('oral', 'conference') );

CREATE  TABLE schema_public.conferences ( 
	conference_id        integer  NOT NULL  ,
	CONSTRAINT pk_conferences PRIMARY KEY ( conference_id )
 );

CREATE  TABLE schema_public.expertise ( 
	id                   integer  NOT NULL  ,
	authors_id           integer  NOT NULL  ,
	"year"               uint2  NOT NULL  ,
	material_type        varchar(255)  NOT NULL  ,
	work_name            varchar(255)  NOT NULL  ,
	is_commercial_base   boolean  NOT NULL  ,
	client_type          varchar(255)  NOT NULL  ,
	CONSTRAINT pk_reviews_0 PRIMARY KEY ( id )
 );

ALTER TABLE schema_public.expertise ADD CONSTRAINT client_type_check CHECK ( client_type in ('Органы власти', 'Бюджетная организация', 'Общественная организация', 'Другое') );

CREATE  TABLE schema_public.field_research_report ( 
	publication_id       integer  NOT NULL  ,
	place                varchar(255)  NOT NULL  ,
	dates                daterange  NOT NULL  ,
	place_with_report    varchar(255)  NOT NULL  ,
	CONSTRAINT pk_field_research_report PRIMARY KEY ( publication_id )
 );

CREATE  TABLE schema_public.field_study ( 
	id                   integer  NOT NULL  ,
	authors_id           integer  NOT NULL  ,
	grant_id             integer    ,
	goal                 varchar(255)  NOT NULL  ,
	region               varchar(255)  NOT NULL  ,
	dates                daterange  NOT NULL  ,
	financing_type       varchar(100)  NOT NULL  ,
	CONSTRAINT pk_field_study PRIMARY KEY ( id )
 );

ALTER TABLE schema_public.field_study ADD CONSTRAINT financing_type_check CHECK ( financing_type IN ('Бюджет', 'Грант', 'Иное') );

CREATE  TABLE schema_public.monographs ( 
	publication_id       integer  NOT NULL  ,
	isbn                 varchar(20)  NOT NULL  ,
	printing             uint2    ,
	publisher            varchar(100)  NOT NULL  ,
	authors_monographs_id integer  NOT NULL  ,
	chapter              text    ,
	has_stamp            boolean    ,
	CONSTRAINT pk_monographs PRIMARY KEY ( publication_id )
 );

CREATE  TABLE schema_public.oral_presentations ( 
	conference_id        integer  NOT NULL  ,
	CONSTRAINT pk_oral_presentations PRIMARY KEY ( conference_id )
 );

CREATE  TABLE schema_public.pop_science_oral ( 
	oral_presentation_id integer  NOT NULL  ,
	organizer            varchar(255)  NOT NULL  ,
	auditory             varchar(255)  NOT NULL  ,
	CONSTRAINT pk_pop_science_oral PRIMARY KEY ( oral_presentation_id )
 );

CREATE  TABLE schema_public.qualifying_work ( 
	review_id            integer  NOT NULL  ,
	author               varchar(255)  NOT NULL  ,
	work_name            varchar(100)  NOT NULL  ,
	CONSTRAINT "pk_qualifying work" PRIMARY KEY ( review_id )
 );

CREATE  TABLE schema_public.scientific_oral ( 
	oral_presentation_id integer  NOT NULL  ,
	CONSTRAINT pk_scientific PRIMARY KEY ( oral_presentation_id )
 );

CREATE  TABLE schema_public.degree_work ( 
	qualifying_work_id   integer  NOT NULL  ,
	degree               varchar(100)  NOT NULL  ,
	type_work            varchar(255)  NOT NULL  ,
	defence_date         date  NOT NULL  ,
	dissertation_council_id uint1  NOT NULL  ,
	CONSTRAINT pk_degree_work PRIMARY KEY ( qualifying_work_id ),
	CONSTRAINT unq_degree_work_dissertation_council_id UNIQUE ( dissertation_council_id ) 
 );

ALTER TABLE schema_public.degree_work ADD CONSTRAINT degree CHECK ( degree in ('Доктор', 'Кандидат') );

ALTER TABLE schema_public.degree_work ADD CONSTRAINT type_work CHECK ( type_work in ('Отзыв на автореферат', 'Оппонирование', 'Подготовка заключения ведущей организации') );

CREATE  TABLE schema_public.dissertation_council ( 
	council_id           integer  NOT NULL  ,
	id                   integer  NOT NULL  ,
	organization         varchar(100)  NOT NULL  ,
	CONSTRAINT pk_dissertation_council PRIMARY KEY ( council_id )
 );

CREATE  TABLE schema_public.educational_scientific_oral ( 
	oral_presentation_id integer  NOT NULL  ,
	school               varchar(255)  NOT NULL  ,
	auditory             varchar(255)  NOT NULL  ,
	CONSTRAINT pk_educational_scientific_oral PRIMARY KEY ( oral_presentation_id )
 );

ALTER TABLE schema_public.educational_scientific_oral ADD CONSTRAINT cns_educational_scientific_oral CHECK ( auditory in ('Ученики', 'Учителя', 'Родители') );

CREATE  TABLE schema_public.masters_work ( 
	qualifying_work_id   integer  NOT NULL  ,
	university           varchar(100)  NOT NULL  ,
	CONSTRAINT pk_masters_work PRIMARY KEY ( qualifying_work_id )
 );

CREATE  TABLE schema_public.media_oral ( 
	oral_presentation_id integer  NOT NULL  ,
	name_media           varchar(100)  NOT NULL  ,
	type_media           varchar(255)  NOT NULL  ,
	CONSTRAINT pk_media_oral PRIMARY KEY ( oral_presentation_id )
 );

ALTER TABLE schema_public.articles ADD CONSTRAINT fk_articles_publications FOREIGN KEY ( publication_id ) REFERENCES schema_public.publications( id ) ON DELETE CASCADE;

ALTER TABLE schema_public.collection ADD CONSTRAINT fk_collection_of_reps_articles FOREIGN KEY ( publication_id ) REFERENCES schema_public.publications( id ) ON DELETE CASCADE;

ALTER TABLE schema_public.conference_presentations ADD CONSTRAINT fk_conference_presentations FOREIGN KEY ( authors_id ) REFERENCES schema_public.object_authors( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.conferences ADD CONSTRAINT fk_conferences_articles FOREIGN KEY ( conference_id ) REFERENCES schema_public.conference_presentations( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.degree_work ADD CONSTRAINT "fk_degree_work_qualifying work" FOREIGN KEY ( qualifying_work_id ) REFERENCES schema_public.qualifying_work( review_id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.dissertation_council ADD CONSTRAINT fk_dissertation_council_degree_work_0 FOREIGN KEY ( council_id ) REFERENCES schema_public.degree_work( dissertation_council_id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.educational_scientific_oral ADD CONSTRAINT fk_educational_scientific_oral_author FOREIGN KEY ( oral_presentation_id ) REFERENCES schema_public.oral_presentations( conference_id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.expertise ADD CONSTRAINT fk_reviews_authors_0 FOREIGN KEY ( authors_id ) REFERENCES schema_public.object_authors( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.field_research_report ADD CONSTRAINT fk_field_research_report FOREIGN KEY ( publication_id ) REFERENCES schema_public.publications( id ) ON DELETE CASCADE;

ALTER TABLE schema_public.field_study ADD CONSTRAINT fk_field_study_object_authors FOREIGN KEY ( authors_id ) REFERENCES schema_public.object_authors( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.field_study ADD CONSTRAINT fk_field_study_grants FOREIGN KEY ( grant_id ) REFERENCES schema_public.grants( id )  ON UPDATE CASCADE;

ALTER TABLE schema_public.masters_work ADD CONSTRAINT "fk_masters_work_qualifying work" FOREIGN KEY ( qualifying_work_id ) REFERENCES schema_public.qualifying_work( review_id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.media_oral ADD CONSTRAINT fk_media_oral_author FOREIGN KEY ( oral_presentation_id ) REFERENCES schema_public.oral_presentations( conference_id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.monographs ADD CONSTRAINT fk_monographs_publications FOREIGN KEY ( publication_id ) REFERENCES schema_public.publications( id ) ON DELETE CASCADE;

ALTER TABLE schema_public.object_authors ADD CONSTRAINT fk_object_authors_author FOREIGN KEY ( authors_id ) REFERENCES schema_public.authors( id_object ) ON DELETE CASCADE;

ALTER TABLE schema_public.oral_presentations ADD CONSTRAINT fk_oral_presentations_null FOREIGN KEY ( conference_id ) REFERENCES schema_public.conference_presentations( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.organizational_work ADD CONSTRAINT fk_organizational_work_object_authors FOREIGN KEY ( authors_id ) REFERENCES schema_public.object_authors( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.pop_science_oral ADD CONSTRAINT fk_pop_science_oral_author FOREIGN KEY ( oral_presentation_id ) REFERENCES schema_public.oral_presentations( conference_id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.publications ADD CONSTRAINT fk_publications_object_authors FOREIGN KEY ( authors_id ) REFERENCES schema_public.object_authors( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.publications ADD CONSTRAINT fk_publications_grants FOREIGN KEY ( grant_id ) REFERENCES schema_public.grants( id )  ON UPDATE CASCADE;

ALTER TABLE schema_public.qualifying_work ADD CONSTRAINT "fk_qualifying work_reviews" FOREIGN KEY ( review_id ) REFERENCES schema_public.reviews( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.reviews ADD CONSTRAINT fk_reviews_authors FOREIGN KEY ( authors_id ) REFERENCES schema_public.object_authors( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.scientific_guidance ADD CONSTRAINT fk_scientific_guidance_object_authors FOREIGN KEY ( authors_id ) REFERENCES schema_public.object_authors( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.scientific_oral ADD CONSTRAINT fk_scientific FOREIGN KEY ( oral_presentation_id ) REFERENCES schema_public.oral_presentations( conference_id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.scientific_work ADD CONSTRAINT fk_scientific_work_reviews FOREIGN KEY ( review_id ) REFERENCES schema_public.reviews( id ) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE schema_public.teaching_activities ADD CONSTRAINT fk_teaching_activities_object_authors FOREIGN KEY ( authors_id ) REFERENCES schema_public.object_authors( id ) ON DELETE CASCADE ON UPDATE CASCADE;

COMMENT ON CONSTRAINT fk_conference_presentations ON schema_public.conference_presentations IS 'Дополнительно добавляется ''object_type = conference''';

COMMENT ON CONSTRAINT fk_publications_object_authors ON schema_public.publications IS 'Дополнительно добавляется ''object_type = publication''';

COMMENT ON TABLE schema_public.authors IS 'Автор объекта (публикация, рецензирования, etc.)
Тут только НАШИ авторы

idx - индекс
id - псевдо-номер объекта, генерируемый в `authors-obj-authors-table`';

COMMENT ON COLUMN schema_public.authors.id_employee IS 'Номер сотрудника в БД';

COMMENT ON COLUMN schema_public.authors.department_at_moment IS 'ID (?) департамента, в котором соостоял сотрудник на момент публикации';

COMMENT ON COLUMN schema_public.authors.affiliation IS 'Будет храниться как число объектов, которые указал сотрудник.

До уточнения - 1';

COMMENT ON COLUMN schema_public.authors."role" IS 'Роль';

COMMENT ON TABLE schema_public."formulas(json)" IS 'Будут храниться в формате ключ-коэффициент, где ключ - двукомпонентный (таблица + столбец)

Дополнительно везде будет добавляться WHERE, если нужно';

COMMENT ON TABLE schema_public.grants IS 'При нажатии на кнопку "добавить грант" в публикациях и полевых исследованиях, сделать автодополнение уже существующих грантов (чтобы если он уже существовал в системе, то человек мог на него просто кликнуть, а если нет - то нсоздать новый грант в системе)';

COMMENT ON TABLE schema_public.object_authors IS 'Сопоставляет объект - набору авторов';

COMMENT ON COLUMN schema_public.publications.grant_id IS 'NULL - не по гранту';

COMMENT ON COLUMN schema_public.publications.total_affiliation IS 'Не финальная аффиляция.

Сюда она записывается как 1 / real_affilation';

COMMENT ON COLUMN schema_public.publications.foreign_work IS 'Люди с нулевой аффиляцией

Пишутся ФИО';

COMMENT ON COLUMN schema_public.publications.count_foreign_work IS 'Количество людей с 0-й аффиляцией';

COMMENT ON COLUMN schema_public.reviews.authors_id IS '!БЕЗ АФФИЛЯЦИЙ!';

COMMENT ON COLUMN schema_public.scientific_guidance.authors_id IS '!Может быть лишь 1 автор!';

COMMENT ON COLUMN schema_public.scientific_guidance.defence_date IS 'Если не защитил - NONE';

COMMENT ON COLUMN schema_public.scientific_work.authors IS 'Не null, если монография';

COMMENT ON COLUMN schema_public.scientific_work.journal IS 'Не null, если статья';

COMMENT ON COLUMN schema_public.teaching_activities.authors_id IS 'Может быть лишь 1 автор!';

COMMENT ON COLUMN schema_public.teaching_activities.organization IS 'Если внешняя';

COMMENT ON COLUMN schema_public.articles.type_journal IS 'Научная

Вид журнала

Вместо того, чтобы создавать отдельные подтаблицы, можно будет смотреть по NULL или не NULL.';

COMMENT ON COLUMN schema_public.expertise.authors_id IS '!БЕЗ АФФИЛЯЦИЙ!';

COMMENT ON TABLE schema_public.field_research_report IS '!Нет общей аффиляции!';

COMMENT ON COLUMN schema_public.field_research_report.place_with_report IS 'URL / physical location path';

COMMENT ON TABLE schema_public.field_study IS 'Продумать автодополнение информации / поиск полевых исследований';

COMMENT ON COLUMN schema_public.field_study.authors_id IS '!один автор!

(Хотя, в теории, можно добавлять новых)';

COMMENT ON COLUMN schema_public.monographs.chapter IS 'Раздел';

COMMENT ON COLUMN schema_public.monographs.has_stamp IS 'Научная';

COMMENT ON TABLE schema_public.pop_science_oral IS '!без статуса!';

COMMENT ON COLUMN schema_public.qualifying_work.author IS 'Автор работы

ФИО';

COMMENT ON TABLE schema_public.educational_scientific_oral IS '!Название == тема.
При выводе это учесть!

!без статуса!
!без примерного количества участников!';

COMMENT ON COLUMN schema_public.educational_scientific_oral.school IS 'Возможно, стоит оставить это просто в месте проведения';

COMMENT ON TABLE schema_public.media_oral IS 'Рефакторинг(?)

Так как то же название медиа, думаю, можно перенести в название конференции';