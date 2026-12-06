--
-- PostgreSQL database dump
--

\restrict UHDc560BADFwCtnlzCJi3cxE0UXrJEuVdyA8S7KcbwIkAQK48dOoGc1PSu5xGO7

-- Dumped from database version 17.12
-- Dumped by pg_dump version 17.12

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: btree_gist; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA public;


--
-- Name: EXTENSION btree_gist; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION btree_gist IS 'support for indexing common datatypes in GiST';


--
-- Name: bookings_validate_status_transition(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.bookings_validate_status_transition() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        BEGIN
            IF NEW.status IS NOT DISTINCT FROM OLD.status THEN
                RETURN NEW;
            END IF;
            IF (OLD.status, NEW.status) IN (
                ('hold', 'confirmed'),
                ('hold', 'expired'),
                ('hold', 'cancelled'),
                ('confirmed', 'cancelled')
            ) THEN
                RETURN NEW;
            END IF;
            RAISE EXCEPTION 'Недопустимий перехід статусу бронювання: % -> %', OLD.status, NEW.status
                USING ERRCODE = 'check_violation';
        END;
        $$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: booking_audit_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.booking_audit_logs (
    id bigint NOT NULL,
    booking_id bigint NOT NULL,
    changed_by_user_id bigint,
    old_status character varying(20),
    new_status character varying(20) NOT NULL,
    reason character varying(255),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_audit_valid_new_status CHECK (((new_status)::text = ANY ((ARRAY['hold'::character varying, 'confirmed'::character varying, 'expired'::character varying, 'cancelled'::character varying])::text[]))),
    CONSTRAINT ck_audit_valid_old_status CHECK (((old_status IS NULL) OR ((old_status)::text = ANY ((ARRAY['hold'::character varying, 'confirmed'::character varying, 'expired'::character varying, 'cancelled'::character varying])::text[]))))
);


--
-- Name: booking_audit_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.booking_audit_logs ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.booking_audit_logs_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: booking_extra_services; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.booking_extra_services (
    id bigint NOT NULL,
    booking_id bigint NOT NULL,
    extra_service_id bigint NOT NULL,
    quantity integer DEFAULT 1 NOT NULL,
    price_at_booking numeric(12,2) NOT NULL,
    CONSTRAINT ck_booking_extra_services_non_negative_price CHECK ((price_at_booking >= (0)::numeric)),
    CONSTRAINT ck_booking_extra_services_positive_qty CHECK ((quantity > 0))
);


--
-- Name: booking_extra_services_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.booking_extra_services ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.booking_extra_services_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: bookings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.bookings (
    id bigint NOT NULL,
    unit_id bigint NOT NULL,
    user_id bigint NOT NULL,
    check_in_date date NOT NULL,
    check_out_date date NOT NULL,
    stay_period tstzrange NOT NULL,
    status character varying(20) DEFAULT 'hold'::character varying NOT NULL,
    expires_at timestamp with time zone,
    total_amount numeric(12,2) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_bookings_non_negative_amount CHECK ((total_amount >= (0)::numeric)),
    CONSTRAINT ck_bookings_valid_dates CHECK ((check_out_date > check_in_date)),
    CONSTRAINT ck_bookings_valid_status CHECK (((status)::text = ANY ((ARRAY['hold'::character varying, 'confirmed'::character varying, 'expired'::character varying, 'cancelled'::character varying])::text[])))
);


--
-- Name: bookings_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.bookings ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.bookings_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: categories; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.categories (
    id bigint NOT NULL,
    name character varying(120) NOT NULL,
    base_price_per_night numeric(12,2) NOT NULL,
    capacity integer NOT NULL,
    description text,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_categories_positive_capacity CHECK ((capacity > 0)),
    CONSTRAINT ck_categories_positive_price CHECK ((base_price_per_night > (0)::numeric))
);


--
-- Name: categories_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.categories ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.categories_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: extra_services; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.extra_services (
    id bigint NOT NULL,
    name character varying(150) NOT NULL,
    price numeric(12,2) NOT NULL,
    description text,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_extra_services_non_negative_price CHECK ((price >= (0)::numeric))
);


--
-- Name: extra_services_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.extra_services ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.extra_services_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: locations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.locations (
    id bigint NOT NULL,
    name character varying(150) NOT NULL,
    region character varying(150) NOT NULL,
    address character varying(255) NOT NULL,
    description text,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: locations_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.locations ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.locations_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: payment_transactions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.payment_transactions (
    id bigint NOT NULL,
    booking_id bigint NOT NULL,
    transaction_ref uuid NOT NULL,
    amount numeric(12,2) NOT NULL,
    status character varying(20) DEFAULT 'pending'::character varying NOT NULL,
    provider character varying(30) DEFAULT 'mock'::character varying NOT NULL,
    failure_reason character varying(255),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_payment_transactions_positive_amount CHECK ((amount > (0)::numeric)),
    CONSTRAINT ck_payment_transactions_valid_status CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'completed'::character varying, 'failed'::character varying])::text[])))
);


--
-- Name: payment_transactions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.payment_transactions ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.payment_transactions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: roles; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.roles (
    id bigint NOT NULL,
    name character varying(50) NOT NULL,
    description character varying(255),
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: roles_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.roles ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.roles_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: units; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.units (
    id bigint NOT NULL,
    location_id bigint NOT NULL,
    category_id bigint NOT NULL,
    name character varying(150) NOT NULL,
    description text,
    image_path character varying(500) NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: units_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.units ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.units_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id bigint NOT NULL,
    role_id bigint NOT NULL,
    email character varying(255) NOT NULL,
    password_hash character varying(255) NOT NULL,
    full_name character varying(150) NOT NULL,
    phone character varying(30),
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.users ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.users_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Data for Name: booking_audit_logs; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.booking_audit_logs (id, booking_id, changed_by_user_id, old_status, new_status, reason, created_at) FROM stdin;
\.


--
-- Data for Name: booking_extra_services; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.booking_extra_services (id, booking_id, extra_service_id, quantity, price_at_booking) FROM stdin;
\.


--
-- Data for Name: bookings; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.bookings (id, unit_id, user_id, check_in_date, check_out_date, stay_period, status, expires_at, total_amount, created_at) FROM stdin;
\.


--
-- Data for Name: categories; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.categories (id, name, base_price_per_night, capacity, description, is_active, created_at) FROM stdin;
1	Сафарі-тент	1800.00	2	Двомісний намет на деревʼяному подіумі з терасою.	t	2026-12-06 20:03:00.904156+02
2	Геокупол	2600.00	2	Сферичний будиночок із панорамним вікном та каміном.	t	2026-12-06 20:03:00.904156+02
3	Барнхаус	3500.00	4	Сімейний скандинавський будиночок із кухнею та двома спальнями.	t	2026-12-06 20:03:00.904156+02
\.


--
-- Data for Name: extra_services; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.extra_services (id, name, price, description, is_active, created_at) FROM stdin;
1	Чан на дровах (2 години)	1200.00	Гарячий карпатський чан із хвойним екстрактом.	t	2026-12-06 20:03:00.904156+02
2	Сніданок у будиночок	350.00	Домашній сніданок на двох із локальних продуктів.	t	2026-12-06 20:03:00.904156+02
3	Набір дров для каміну	200.00	Звʼязка сухих дубових дров і розпалювач.	t	2026-12-06 20:03:00.904156+02
\.


--
-- Data for Name: locations; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.locations (id, name, region, address, description, is_active, created_at) FROM stdin;
1	Сосновий Бір	Київська область	с. Лісове, вул. Соснова, 12	Тихий екоглемпінг серед соснового лісу біля озера.	t	2026-12-06 20:03:00.904156+02
2	Карпатська Поляна	Івано-Франківська область	смт Верховина, ур. Полонина, 4	Панорамні будиночки з видом на гірські хребти.	t	2026-12-06 20:03:00.904156+02
\.


--
-- Data for Name: payment_transactions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.payment_transactions (id, booking_id, transaction_ref, amount, status, provider, failure_reason, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: roles; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.roles (id, name, description, created_at) FROM stdin;
1	client	Клієнт (бронювання та оплата)	2026-12-06 20:03:00.904156+02
2	manager	Менеджер комплексу (довідники, усі броні, аудит)	2026-12-06 20:03:00.904156+02
\.


--
-- Data for Name: units; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.units (id, location_id, category_id, name, description, image_path, is_active, created_at) FROM stdin;
1	1	1	Тент «Хвоя-1»	Затишний сафарі-тент біля берега озера з гамаком.	/media/units/unit-1.svg	t	2026-12-06 20:03:00.904156+02
2	1	2	Купол «Зоряний»	Панорамний геокупол із видом на сосновий ліс.	/media/units/unit-2.svg	t	2026-12-06 20:03:00.904156+02
3	1	3	Барнхаус «Озерний»	Просторий будинок для компанії або родини до 4 осіб.	/media/units/unit-3.svg	t	2026-12-06 20:03:00.904156+02
4	2	1	Тент «Полонина»	Літній намет на висоті 900 м з індивідуальною зоною барбекю.	/media/units/unit-4.svg	t	2026-12-06 20:03:00.904156+02
5	2	2	Купол «Говерла View»	Теплий геокупол із каміном та оглядовою терасою.	/media/units/unit-5.svg	t	2026-12-06 20:03:00.904156+02
6	2	3	Барнхаус «Смерека»	Двокімнатний котедж у сучасному стилі посеред гір.	/media/units/unit-6.svg	t	2026-12-06 20:03:00.904156+02
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.users (id, role_id, email, password_hash, full_name, phone, is_active, created_at) FROM stdin;
1	2	manager@glamping.local	$argon2id$v=19$m=65536,t=3,p=4$5jTCNQmskh6v2UV4Q0RFXA$OOlE0wMjLU2KoOezDFTeHB0uHct8w/We4h5g2waQQU4	Адміністратор Комплексу	+380501234567	t	2026-12-06 20:03:00.904156+02
\.


--
-- Name: booking_audit_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.booking_audit_logs_id_seq', 1, false);


--
-- Name: booking_extra_services_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.booking_extra_services_id_seq', 1, false);


--
-- Name: bookings_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.bookings_id_seq', 1, false);


--
-- Name: categories_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.categories_id_seq', 3, true);


--
-- Name: extra_services_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.extra_services_id_seq', 3, true);


--
-- Name: locations_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.locations_id_seq', 2, true);


--
-- Name: payment_transactions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.payment_transactions_id_seq', 1, false);


--
-- Name: roles_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.roles_id_seq', 2, true);


--
-- Name: units_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.units_id_seq', 6, true);


--
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.users_id_seq', 1, true);


--
-- Name: booking_audit_logs booking_audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.booking_audit_logs
    ADD CONSTRAINT booking_audit_logs_pkey PRIMARY KEY (id);


--
-- Name: booking_extra_services booking_extra_services_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.booking_extra_services
    ADD CONSTRAINT booking_extra_services_pkey PRIMARY KEY (id);


--
-- Name: bookings bookings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT bookings_pkey PRIMARY KEY (id);


--
-- Name: categories categories_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.categories
    ADD CONSTRAINT categories_pkey PRIMARY KEY (id);


--
-- Name: bookings ex_bookings_no_overlap; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT ex_bookings_no_overlap EXCLUDE USING gist (unit_id WITH =, stay_period WITH &&) WHERE (((status)::text = ANY ((ARRAY['hold'::character varying, 'confirmed'::character varying])::text[])));


--
-- Name: extra_services extra_services_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.extra_services
    ADD CONSTRAINT extra_services_name_key UNIQUE (name);


--
-- Name: extra_services extra_services_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.extra_services
    ADD CONSTRAINT extra_services_pkey PRIMARY KEY (id);


--
-- Name: locations locations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.locations
    ADD CONSTRAINT locations_pkey PRIMARY KEY (id);


--
-- Name: payment_transactions payment_transactions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_transactions
    ADD CONSTRAINT payment_transactions_pkey PRIMARY KEY (id);


--
-- Name: payment_transactions payment_transactions_transaction_ref_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_transactions
    ADD CONSTRAINT payment_transactions_transaction_ref_key UNIQUE (transaction_ref);


--
-- Name: roles roles_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.roles
    ADD CONSTRAINT roles_name_key UNIQUE (name);


--
-- Name: roles roles_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.roles
    ADD CONSTRAINT roles_pkey PRIMARY KEY (id);


--
-- Name: units units_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.units
    ADD CONSTRAINT units_pkey PRIMARY KEY (id);


--
-- Name: booking_extra_services uq_booking_extra_service_pair; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.booking_extra_services
    ADD CONSTRAINT uq_booking_extra_service_pair UNIQUE (booking_id, extra_service_id);


--
-- Name: users users_email_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: ix_booking_audit_logs_booking_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_booking_audit_logs_booking_id ON public.booking_audit_logs USING btree (booking_id);


--
-- Name: ix_bookings_unit_status_expires; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_bookings_unit_status_expires ON public.bookings USING btree (unit_id, status, expires_at);


--
-- Name: ix_bookings_user_created; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_bookings_user_created ON public.bookings USING btree (user_id, created_at);


--
-- Name: ix_payment_transactions_booking_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_payment_transactions_booking_id ON public.payment_transactions USING btree (booking_id);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: bookings trg_bookings_validate_status; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_bookings_validate_status BEFORE UPDATE OF status ON public.bookings FOR EACH ROW EXECUTE FUNCTION public.bookings_validate_status_transition();


--
-- Name: booking_audit_logs booking_audit_logs_booking_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.booking_audit_logs
    ADD CONSTRAINT booking_audit_logs_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES public.bookings(id) ON DELETE RESTRICT;


--
-- Name: booking_audit_logs booking_audit_logs_changed_by_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.booking_audit_logs
    ADD CONSTRAINT booking_audit_logs_changed_by_user_id_fkey FOREIGN KEY (changed_by_user_id) REFERENCES public.users(id) ON DELETE RESTRICT;


--
-- Name: booking_extra_services booking_extra_services_booking_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.booking_extra_services
    ADD CONSTRAINT booking_extra_services_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES public.bookings(id) ON DELETE CASCADE;


--
-- Name: booking_extra_services booking_extra_services_extra_service_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.booking_extra_services
    ADD CONSTRAINT booking_extra_services_extra_service_id_fkey FOREIGN KEY (extra_service_id) REFERENCES public.extra_services(id) ON DELETE RESTRICT;


--
-- Name: bookings bookings_unit_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT bookings_unit_id_fkey FOREIGN KEY (unit_id) REFERENCES public.units(id) ON DELETE RESTRICT;


--
-- Name: bookings bookings_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.bookings
    ADD CONSTRAINT bookings_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE RESTRICT;


--
-- Name: payment_transactions payment_transactions_booking_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_transactions
    ADD CONSTRAINT payment_transactions_booking_id_fkey FOREIGN KEY (booking_id) REFERENCES public.bookings(id) ON DELETE RESTRICT;


--
-- Name: units units_category_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.units
    ADD CONSTRAINT units_category_id_fkey FOREIGN KEY (category_id) REFERENCES public.categories(id) ON DELETE RESTRICT;


--
-- Name: units units_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.units
    ADD CONSTRAINT units_location_id_fkey FOREIGN KEY (location_id) REFERENCES public.locations(id) ON DELETE RESTRICT;


--
-- Name: users users_role_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_role_id_fkey FOREIGN KEY (role_id) REFERENCES public.roles(id) ON DELETE RESTRICT;


--
-- PostgreSQL database dump complete
--

\unrestrict UHDc560BADFwCtnlzCJi3cxE0UXrJEuVdyA8S7KcbwIkAQK48dOoGc1PSu5xGO7

