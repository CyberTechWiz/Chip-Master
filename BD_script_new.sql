/*==============================================================*/
/* DBMS name:      PostgreSQL 9.x                               */
/* Created on:     24.11.2025 21:01:06                          */
/*==============================================================*/


drop index Client_PK;

drop table Client;

drop index Employee_PK;

drop table Employee;

drop index contains2_FK;

drop index contains1_FK;

drop index contains_PK;

drop table contains;

drop index device_PK;

drop table device;

drop index amounts_to_FK;

drop index ord_PK;

drop table ord;

drop index part_PK;

drop table part;

drop index perfoms_FK;

drop index perfoms2_FK;

drop index perfoms_PK;

drop table perfoms;

drop index performs2_FK;

drop index performs3_FK;

drop index performs2_PK;

drop table performs2;

drop index requires_FK;

drop index requires2_FK;

drop index requires_PK;

drop table requires;

drop index supplier_PK;

drop table supplier;

drop index work_order_compiler;

drop index employee_id;

drop index client_id;

drop index device_id;

drop index "work-order_PK";

drop table work_order;

/*==============================================================*/
/* Table: Client                                                */
/*==============================================================*/
create table Client (
   client_id            SERIAL               not null,
   client_fullname      VARCHAR(30)          not null,
   client_number        VARCHAR(10)          null,
   client_mail          VARCHAR(30)          null,
   constraint PK_CLIENT primary key (client_id)
);

/*==============================================================*/
/* Index: Client_PK                                             */
/*==============================================================*/
create unique index Client_PK on Client (
client_id
);

/*==============================================================*/
/* Table: Employee                                              */
/*==============================================================*/
create table Employee (
   employee_fullname    VARCHAR(30)          not null,
   employee_position    VARCHAR(13)          not null,
   employee_login       SERIAL               not null,
   employee_password    VARCHAR(64)          not null,
   constraint PK_EMPLOYEE primary key (employee_fullname)
);

/*==============================================================*/
/* Index: Employee_PK                                           */
/*==============================================================*/
create unique index Employee_PK on Employee (
employee_fullname
);

/*==============================================================*/
/* Table: contains                                              */
/*==============================================================*/
create table contains (
   part_article         VARCHAR(30)          not null,
   ord_number           INT4                 not null,
   contains_number      VARCHAR(5)           not null,
   constraint PK_CONTAINS primary key (part_article, ord_number)
);

/*==============================================================*/
/* Index: contains_PK                                           */
/*==============================================================*/
create unique index contains_PK on contains (
part_article,
ord_number
);

/*==============================================================*/
/* Index: contains1_FK                                          */
/*==============================================================*/
create  index contains1_FK on contains (
ord_number
);

/*==============================================================*/
/* Index: contains2_FK                                          */
/*==============================================================*/
create  index contains2_FK on contains (
part_article
);

/*==============================================================*/
/* Table: device                                                */
/*==============================================================*/
create table device (
   device_id            SERIAL               not null,
   device_type          VARCHAR(10)          not null,
   device_brand         VARCHAR(30)          not null,
   device_model         VARCHAR(50)          not null,
   device_serial        VARCHAR(20)          not null,
   constraint PK_DEVICE primary key (device_id)
);

/*==============================================================*/
/* Index: device_PK                                             */
/*==============================================================*/
create unique index device_PK on device (
device_id
);

/*==============================================================*/
/* Table: ord                                                   */
/*==============================================================*/
create table ord (
   ord_number           SERIAL               not null,
   employee_fullname    VARCHAR(30)          null,
   ord_date             DATE                 not null,
   ord_status           BOOL                 not null,
   ord_summ             NUMERIC              not null,
   constraint PK_ORD primary key (ord_number)
);

/*==============================================================*/
/* Index: ord_PK                                                */
/*==============================================================*/
create unique index ord_PK on ord (
ord_number
);

/*==============================================================*/
/* Index: amounts_to_FK                                         */
/*==============================================================*/
create  index amounts_to_FK on ord (
employee_fullname
);

/*==============================================================*/
/* Table: part                                                  */
/*==============================================================*/
create table part (
   part_name            VARCHAR(30)          not null,
   part_article         VARCHAR(30)          not null,
   part_price           NUMERIC              not null,
   part_sell            NUMERIC              null,
   part_number          INT2                 not null,
   constraint PK_PART primary key (part_article)
);

/*==============================================================*/
/* Index: part_PK                                               */
/*==============================================================*/
create unique index part_PK on part (
part_article
);

/*==============================================================*/
/* Table: perfoms                                               */
/*==============================================================*/
create table perfoms (
   "work-order_id"      INT4                 not null,
   employee_fullname    VARCHAR(30)          not null,
   constraint PK_PERFOMS primary key ("work-order_id", employee_fullname)
);

/*==============================================================*/
/* Index: perfoms_PK                                            */
/*==============================================================*/
create unique index perfoms_PK on perfoms (
"work-order_id",
employee_fullname
);

/*==============================================================*/
/* Index: perfoms2_FK                                           */
/*==============================================================*/
create  index perfoms2_FK on perfoms (
employee_fullname
);

/*==============================================================*/
/* Index: perfoms_FK                                            */
/*==============================================================*/
create  index perfoms_FK on perfoms (
"work-order_id"
);

/*==============================================================*/
/* Table: performs2                                             */
/*==============================================================*/
create table performs2 (
   supplier_name        VARCHAR(50)          not null,
   ord_number           INT4                 not null,
   constraint PK_PERFORMS2 primary key (supplier_name, ord_number)
);

/*==============================================================*/
/* Index: performs2_PK                                          */
/*==============================================================*/
create unique index performs2_PK on performs2 (
supplier_name,
ord_number
);

/*==============================================================*/
/* Index: performs3_FK                                          */
/*==============================================================*/
create  index performs3_FK on performs2 (
ord_number
);

/*==============================================================*/
/* Index: performs2_FK                                          */
/*==============================================================*/
create  index performs2_FK on performs2 (
supplier_name
);

/*==============================================================*/
/* Table: requires                                              */
/*==============================================================*/
create table requires (
   "work-order_id"      INT4                 not null,
   part_article         VARCHAR(30)          not null,
   constraint PK_REQUIRES primary key ("work-order_id", part_article)
);

/*==============================================================*/
/* Index: requires_PK                                           */
/*==============================================================*/
create unique index requires_PK on requires (
"work-order_id",
part_article
);

/*==============================================================*/
/* Index: requires2_FK                                          */
/*==============================================================*/
create  index requires2_FK on requires (
part_article
);

/*==============================================================*/
/* Index: requires_FK                                           */
/*==============================================================*/
create  index requires_FK on requires (
"work-order_id"
);

/*==============================================================*/
/* Table: supplier                                              */
/*==============================================================*/
create table supplier (
   supplier_name        VARCHAR(50)          not null,
   supplier_fullname    VARCHAR(30)          not null,
   supplier_number      VARCHAR(10)          not null,
   constraint PK_SUPPLIER primary key (supplier_name)
);

/*==============================================================*/
/* Index: supplier_PK                                           */
/*==============================================================*/
create unique index supplier_PK on supplier (
supplier_name
);

/*==============================================================*/
/* Table: work_order                                            */
/*==============================================================*/
create table work_order (
   work_order_diagnostic_result VARCHAR(100)         null,
   work_order_data_diagnostic DATE                 null,
   "work-order_id"      SERIAL               not null,
   device_id            INT4                 null,
   client_id            INT4                 not null,
   employee_fullname    VARCHAR(30)          not null,
   work_order_appointment_data DATE                 not null,
   work_order_planned_date DATE                 not null,
   work_order_status    VARCHAR(15)          not null,
   work_order_description VARCHAR(50)          not null,
   work_order_price     MONEY                null,
   work_order_benefit   MONEY                null,
   constraint PK_WORK_ORDER primary key ("work-order_id")
);

/*==============================================================*/
/* Index: "work-order_PK"                                       */
/*==============================================================*/
create unique index "work-order_PK" on work_order (
"work-order_id"
);

/*==============================================================*/
/* Index: device_id                                             */
/*==============================================================*/
create  index device_id on work_order (
device_id
);

/*==============================================================*/
/* Index: client_id                                             */
/*==============================================================*/
create  index client_id on work_order (
client_id
);

/*==============================================================*/
/* Index: employee_id                                           */
/*==============================================================*/
create  index employee_id on work_order (
employee_fullname
);

/*==============================================================*/
/* Index: work_order_compiler                                   */
/*==============================================================*/
create  index work_order_compiler on work_order (
employee_fullname
);

alter table contains
   add constraint FK_CONTAINS_CONTAINS1_ORD foreign key (ord_number)
      references ord (ord_number)
      on delete cascade on update cascade;

alter table contains
   add constraint FK_CONTAINS_CONTAINS2_PART foreign key (part_article)
      references part (part_article)
      on delete restrict on update cascade;

alter table ord
   add constraint FK_ORD_AMOUNTS_T_EMPLOYEE foreign key (employee_fullname)
      references Employee (employee_fullname)
      on delete cascade on update set null;

alter table perfoms
   add constraint FK_PERFOMS_PERFOMS_WORK_ORD foreign key ("work-order_id")
      references work_order ("work-order_id")
      on delete cascade on update cascade;

alter table perfoms
   add constraint FK_PERFOMS_PERFOMS2_EMPLOYEE foreign key (employee_fullname)
      references Employee (employee_fullname)
      on delete cascade on update cascade;

alter table performs2
   add constraint FK_PERFORMS_PERFORMS2_SUPPLIER foreign key (supplier_name)
      references supplier (supplier_name)
      on delete restrict on update restrict;

alter table performs2
   add constraint FK_PERFORMS_PERFORMS3_ORD foreign key (ord_number)
      references ord (ord_number)
      on delete cascade on update cascade;

alter table requires
   add constraint FK_REQUIRES_REQUIRES_WORK_ORD foreign key ("work-order_id")
      references work_order ("work-order_id")
      on delete restrict on update cascade;

alter table requires
   add constraint FK_REQUIRES_REQUIRES2_PART foreign key (part_article)
      references part (part_article)
      on delete restrict on update restrict;

alter table work_order
   add constraint FK_WORK_ORD_AMOUNTS_EMPLOYEE foreign key (employee_fullname)
      references Employee (employee_fullname)
      on delete cascade on update set null;

alter table work_order
   add constraint FK_WORK_ORD_REGISTERE_DEVICE foreign key (device_id)
      references device (device_id)
      on delete set null on update cascade;

alter table work_order
   add constraint FK_WORK_ORD_SERVES_CLIENT foreign key (client_id)
      references Client (client_id)
      on delete restrict on update cascade;

