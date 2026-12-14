-- SQL de referencia de las migraciones Django (MySQL).
-- No sustituye migrate: las operaciones Python no se ejecutan aquí.
--
-- Create model ContentType
--
CREATE TABLE `django_content_type` (`id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY, `name` varchar(100) NOT NULL, `app_label` varchar(100) NOT NULL, `model` varchar(100) NOT NULL);
--
-- Alter unique_together for contenttype (1 constraint(s))
--
ALTER TABLE `django_content_type` ADD CONSTRAINT `django_content_type_app_label_model_76bd3d3b_uniq` UNIQUE (`app_label`, `model`);
--
-- Create model Permission
--
CREATE TABLE `auth_permission` (`id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY, `name` varchar(50) NOT NULL, `content_type_id` integer NOT NULL, `codename` varchar(100) NOT NULL);
--
-- Create model Group
--
CREATE TABLE `auth_group` (`id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY, `name` varchar(80) NOT NULL UNIQUE);
CREATE TABLE `auth_group_permissions` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `group_id` integer NOT NULL, `permission_id` integer NOT NULL);
--
-- Create model User
--
CREATE TABLE `auth_user` (`id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY, `password` varchar(128) NOT NULL, `last_login` datetime(6) NOT NULL, `is_superuser` bool NOT NULL, `username` varchar(30) NOT NULL UNIQUE, `first_name` varchar(30) NOT NULL, `last_name` varchar(30) NOT NULL, `email` varchar(75) NOT NULL, `is_staff` bool NOT NULL, `is_active` bool NOT NULL, `date_joined` datetime(6) NOT NULL);
CREATE TABLE `auth_user_groups` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `user_id` integer NOT NULL, `group_id` integer NOT NULL);
CREATE TABLE `auth_user_user_permissions` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `user_id` integer NOT NULL, `permission_id` integer NOT NULL);
ALTER TABLE `auth_permission` ADD CONSTRAINT `auth_permission_content_type_id_codename_01ab375a_uniq` UNIQUE (`content_type_id`, `codename`);
ALTER TABLE `auth_permission` ADD CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`);
ALTER TABLE `auth_group_permissions` ADD CONSTRAINT `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` UNIQUE (`group_id`, `permission_id`);
ALTER TABLE `auth_group_permissions` ADD CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`);
ALTER TABLE `auth_group_permissions` ADD CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`);
ALTER TABLE `auth_user_groups` ADD CONSTRAINT `auth_user_groups_user_id_group_id_94350c0c_uniq` UNIQUE (`user_id`, `group_id`);
ALTER TABLE `auth_user_groups` ADD CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);
ALTER TABLE `auth_user_groups` ADD CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`);
ALTER TABLE `auth_user_user_permissions` ADD CONSTRAINT `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` UNIQUE (`user_id`, `permission_id`);
ALTER TABLE `auth_user_user_permissions` ADD CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);
ALTER TABLE `auth_user_user_permissions` ADD CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`);
--
-- Create model AccessSession
--
CREATE TABLE `accounts_accesssession` (`id` char(32) NOT NULL PRIMARY KEY, `refresh_jti` varchar(255) NOT NULL UNIQUE, `created_at` datetime(6) NOT NULL, `expires_at` datetime(6) NOT NULL, `revoked_at` datetime(6) NULL, `user_id` integer NOT NULL);
ALTER TABLE `accounts_accesssession` ADD CONSTRAINT `accounts_accesssession_user_id_e8e3e16f_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);
CREATE INDEX `ix_access_user_exp` ON `accounts_accesssession` (`user_id`, `expires_at`);
--
-- Create model MFADevice
--
CREATE TABLE `accounts_mfadevice` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `encrypted_secret` varchar(128) NOT NULL, `enabled_at` datetime(6) NULL, `last_counter` bigint NOT NULL, `created_at` datetime(6) NOT NULL, `user_id` integer NOT NULL UNIQUE);
ALTER TABLE `accounts_mfadevice` ADD CONSTRAINT `accounts_mfadevice_user_id_e9f8661d_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);
--
-- Create model LogEntry
--
CREATE TABLE `django_admin_log` (`id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY, `action_time` datetime(6) NOT NULL, `object_id` longtext NULL, `object_repr` varchar(200) NOT NULL, `action_flag` smallint UNSIGNED NOT NULL CHECK (`action_flag` >= 0), `change_message` longtext NOT NULL, `content_type_id` integer NULL, `user_id` integer NOT NULL);
ALTER TABLE `django_admin_log` ADD CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`);
ALTER TABLE `django_admin_log` ADD CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);
--
-- Alter field action_time on logentry
--
-- (no-op)
--
-- Alter field action_flag on logentry
--
-- (no-op)
--
-- Change Meta options on contenttype
--
-- (no-op)
--
-- Alter field name on contenttype
--
ALTER TABLE `django_content_type` MODIFY `name` varchar(100) NULL;
--
-- Raw Python operation
--
-- THIS OPERATION CANNOT BE WRITTEN AS SQL
--
-- Remove field name from contenttype
--
ALTER TABLE `django_content_type` DROP COLUMN `name`;
--
-- Alter field name on permission
--
ALTER TABLE `auth_permission` MODIFY `name` varchar(255) NOT NULL;
--
-- Alter field email on user
--
ALTER TABLE `auth_user` MODIFY `email` varchar(254) NOT NULL;
--
-- Alter field username on user
--
-- (no-op)
--
-- Alter field last_login on user
--
ALTER TABLE `auth_user` MODIFY `last_login` datetime(6) NULL;
--
-- Alter field username on user
--
-- (no-op)
--
-- Alter field username on user
--
ALTER TABLE `auth_user` MODIFY `username` varchar(150) NOT NULL;
--
-- Alter field last_name on user
--
ALTER TABLE `auth_user` MODIFY `last_name` varchar(150) NOT NULL;
--
-- Alter field name on group
--
ALTER TABLE `auth_group` MODIFY `name` varchar(150) NOT NULL;
--
-- Raw Python operation
--
-- THIS OPERATION CANNOT BE WRITTEN AS SQL
--
-- Alter field first_name on user
--
ALTER TABLE `auth_user` MODIFY `first_name` varchar(150) NOT NULL;
--
-- Create model Branch
--
CREATE TABLE `fleet_branch` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `created_at` datetime(6) NOT NULL, `updated_at` datetime(6) NOT NULL, `code` varchar(20) NOT NULL UNIQUE, `name` varchar(100) NOT NULL, `city` varchar(80) NOT NULL, `is_active` bool NOT NULL);
--
-- Create model Truck
--
CREATE TABLE `tracker_truck` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `code` varchar(24) NOT NULL UNIQUE, `plate` varchar(18) NOT NULL UNIQUE, `state` varchar(12) NOT NULL, `city` varchar(80) NOT NULL, `latitude` double precision NULL, `longitude` double precision NULL);
--
-- Create model Route
--
CREATE TABLE `tracker_route` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `code` varchar(30) NOT NULL UNIQUE, `name` varchar(120) NOT NULL, `date` date NOT NULL, `is_active` bool NOT NULL, `driver_id` integer NOT NULL, `truck_id` bigint NOT NULL);
--
-- Create model Delivery
--
CREATE TABLE `tracker_delivery` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `client` varchar(130) NOT NULL, `address` varchar(220) NOT NULL, `description` varchar(240) NOT NULL, `client_email` varchar(254) NOT NULL, `priority` smallint UNSIGNED NOT NULL CHECK (`priority` >= 0), `state` varchar(12) NOT NULL, `note` longtext NOT NULL, `evidence` varchar(100) NOT NULL, `completed_at` datetime(6) NULL, `route_id` bigint NOT NULL);
--
-- Create model TemperatureReading
--
CREATE TABLE `tracker_temperaturereading` (`id` char(32) NOT NULL PRIMARY KEY, `recorded_at` datetime(6) NOT NULL, `received_at` datetime(6) NOT NULL, `temperature_c` double precision NOT NULL, `gps_encrypted` longtext NOT NULL, `driver_id` integer NOT NULL, `route_id` bigint NOT NULL, `truck_id` bigint NOT NULL);
--
-- Create model ThermalAlert
--
CREATE TABLE `tracker_thermalalert` (`id` char(32) NOT NULL PRIMARY KEY, `kind` varchar(20) NOT NULL, `started_at` datetime(6) NOT NULL, `detected_at` datetime(6) NOT NULL, `notified_at` datetime(6) NULL, `route_id` bigint NOT NULL);
--
-- Create model DeviceToken
--
CREATE TABLE `tracker_devicetoken` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `token_hash` varchar(64) NOT NULL UNIQUE, `created_at` datetime(6) NOT NULL, `expires_at` datetime(6) NOT NULL, `active` bool NOT NULL, `user_id` integer NOT NULL);
--
-- Create model AssistanceRequest
--
CREATE TABLE `tracker_assistancerequest` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `created_at` datetime(6) NOT NULL, `note` varchar(300) NOT NULL, `requested_by_id` integer NOT NULL, `route_id` bigint NOT NULL);
--
-- Create model AuditEvent
--
CREATE TABLE `tracker_auditevent` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `action` varchar(90) NOT NULL, `detail` varchar(255) NOT NULL, `recorded_at` datetime(6) NOT NULL, `actor_id` integer NULL);
--
-- Create index tracker_temp_route_9d7a6a_idx on field(s) route, recorded_at of model temperaturereading
--
CREATE INDEX `tracker_temp_route_9d7a6a_idx` ON `tracker_temperaturereading` (`route_id`, `recorded_at`);
--
-- Create constraint uq_alert_interval on model thermalalert
--
ALTER TABLE `tracker_thermalalert` ADD CONSTRAINT `uq_alert_interval` UNIQUE (`route_id`, `kind`, `started_at`);
ALTER TABLE `tracker_route` ADD CONSTRAINT `tracker_route_driver_id_c216ad40_fk_auth_user_id` FOREIGN KEY (`driver_id`) REFERENCES `auth_user` (`id`);
ALTER TABLE `tracker_route` ADD CONSTRAINT `tracker_route_truck_id_8eec9e9f_fk_tracker_truck_id` FOREIGN KEY (`truck_id`) REFERENCES `tracker_truck` (`id`);
ALTER TABLE `tracker_delivery` ADD CONSTRAINT `tracker_delivery_route_id_606e5891_fk_tracker_route_id` FOREIGN KEY (`route_id`) REFERENCES `tracker_route` (`id`);
ALTER TABLE `tracker_temperaturereading` ADD CONSTRAINT `tracker_temperaturereading_driver_id_a0278f0c_fk_auth_user_id` FOREIGN KEY (`driver_id`) REFERENCES `auth_user` (`id`);
ALTER TABLE `tracker_temperaturereading` ADD CONSTRAINT `tracker_temperaturereading_route_id_144588aa_fk_tracker_route_id` FOREIGN KEY (`route_id`) REFERENCES `tracker_route` (`id`);
ALTER TABLE `tracker_temperaturereading` ADD CONSTRAINT `tracker_temperaturereading_truck_id_97daad5d_fk_tracker_truck_id` FOREIGN KEY (`truck_id`) REFERENCES `tracker_truck` (`id`);
ALTER TABLE `tracker_thermalalert` ADD CONSTRAINT `tracker_thermalalert_route_id_9461f286_fk_tracker_route_id` FOREIGN KEY (`route_id`) REFERENCES `tracker_route` (`id`);
ALTER TABLE `tracker_devicetoken` ADD CONSTRAINT `tracker_devicetoken_user_id_c485172d_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);
ALTER TABLE `tracker_assistancerequest` ADD CONSTRAINT `tracker_assistancere_requested_by_id_cd6fe939_fk_auth_user` FOREIGN KEY (`requested_by_id`) REFERENCES `auth_user` (`id`);
ALTER TABLE `tracker_assistancerequest` ADD CONSTRAINT `tracker_assistancerequest_route_id_fdbb1d36_fk_tracker_route_id` FOREIGN KEY (`route_id`) REFERENCES `tracker_route` (`id`);
ALTER TABLE `tracker_auditevent` ADD CONSTRAINT `tracker_auditevent_actor_id_223bbd62_fk_auth_user_id` FOREIGN KEY (`actor_id`) REFERENCES `auth_user` (`id`);
--
-- Create model Sensor
--
CREATE TABLE `monitoring_sensor` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `created_at` datetime(6) NOT NULL, `updated_at` datetime(6) NOT NULL, `code` varchar(40) NOT NULL UNIQUE, `status` varchar(15) NOT NULL, `description` varchar(200) NOT NULL);
--
-- Create model SensorAssignment
--
CREATE TABLE `monitoring_sensorassignment` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `created_at` datetime(6) NOT NULL, `updated_at` datetime(6) NOT NULL, `started_at` datetime(6) NOT NULL, `ended_at` datetime(6) NULL, `active_slot` smallint UNSIGNED NULL CHECK (`active_slot` >= 0), `sensor_id` bigint NOT NULL, `truck_id` bigint NOT NULL, CONSTRAINT `uq_sensor_active_slot` UNIQUE (`sensor_id`, `active_slot`), CONSTRAINT `ck_sensor_interval` CHECK ((`ended_at` IS NULL OR `ended_at` > (`started_at`))), CONSTRAINT `ck_sensor_active_slot` CHECK (((`active_slot` = 1 AND `active_slot` IS NOT NULL AND `ended_at` IS NULL) OR (`active_slot` IS NULL AND `ended_at` IS NOT NULL))));
ALTER TABLE `monitoring_sensorassignment` ADD CONSTRAINT `monitoring_sensorass_sensor_id_6f81788f_fk_monitorin` FOREIGN KEY (`sensor_id`) REFERENCES `monitoring_sensor` (`id`);
ALTER TABLE `monitoring_sensorassignment` ADD CONSTRAINT `monitoring_sensorass_truck_id_80580c44_fk_tracker_t` FOREIGN KEY (`truck_id`) REFERENCES `tracker_truck` (`id`);
CREATE INDEX `ix_sensor_start` ON `monitoring_sensorassignment` (`sensor_id`, `started_at`);
--
-- Raw Python operation
--
-- THIS OPERATION CANNOT BE WRITTEN AS SQL
--
-- Add field created_at to truck
--
ALTER TABLE `tracker_truck` ADD COLUMN `created_at` datetime(6) DEFAULT '2026-12-11 13:54:05.914744' NOT NULL;
ALTER TABLE `tracker_truck` ALTER COLUMN `created_at` DROP DEFAULT;
--
-- Add field updated_at to truck
--
ALTER TABLE `tracker_truck` ADD COLUMN `updated_at` datetime(6) DEFAULT '2026-12-11 13:54:05.917257' NOT NULL;
ALTER TABLE `tracker_truck` ALTER COLUMN `updated_at` DROP DEFAULT;
--
-- Add field created_at to route
--
ALTER TABLE `tracker_route` ADD COLUMN `created_at` datetime(6) DEFAULT '2026-12-11 13:54:05.925407' NOT NULL;
ALTER TABLE `tracker_route` ALTER COLUMN `created_at` DROP DEFAULT;
--
-- Add field updated_at to route
--
ALTER TABLE `tracker_route` ADD COLUMN `updated_at` datetime(6) DEFAULT '2026-12-11 13:54:05.937417' NOT NULL;
ALTER TABLE `tracker_route` ALTER COLUMN `updated_at` DROP DEFAULT;
--
-- Add field created_at to delivery
--
ALTER TABLE `tracker_delivery` ADD COLUMN `created_at` datetime(6) DEFAULT '2026-12-11 13:54:05.941553' NOT NULL;
ALTER TABLE `tracker_delivery` ALTER COLUMN `created_at` DROP DEFAULT;
--
-- Add field updated_at to delivery
--
ALTER TABLE `tracker_delivery` ADD COLUMN `updated_at` datetime(6) DEFAULT '2026-12-11 13:54:05.945837' NOT NULL;
ALTER TABLE `tracker_delivery` ALTER COLUMN `updated_at` DROP DEFAULT;
--
-- Add field created_at to thermalalert
--
ALTER TABLE `tracker_thermalalert` ADD COLUMN `created_at` datetime(6) DEFAULT '2026-12-11 13:54:05.949977' NOT NULL;
ALTER TABLE `tracker_thermalalert` ALTER COLUMN `created_at` DROP DEFAULT;
--
-- Add field updated_at to thermalalert
--
ALTER TABLE `tracker_thermalalert` ADD COLUMN `updated_at` datetime(6) DEFAULT '2026-12-11 13:54:05.954431' NOT NULL;
ALTER TABLE `tracker_thermalalert` ALTER COLUMN `updated_at` DROP DEFAULT;
--
-- Add field branch to truck
--
ALTER TABLE `tracker_truck` ADD COLUMN `branch_id` bigint NULL , ADD CONSTRAINT `tracker_truck_branch_id_be3884ce_fk_fleet_branch_id` FOREIGN KEY (`branch_id`) REFERENCES `fleet_branch`(`id`);
--
-- Add field is_active to truck
--
ALTER TABLE `tracker_truck` ADD COLUMN `is_active` bool DEFAULT b'1' NOT NULL;
ALTER TABLE `tracker_truck` ALTER COLUMN `is_active` DROP DEFAULT;
--
-- Add field started_at to route
--
ALTER TABLE `tracker_route` ADD COLUMN `started_at` datetime(6) NULL;
--
-- Add field ended_at to route
--
ALTER TABLE `tracker_route` ADD COLUMN `ended_at` datetime(6) NULL;
--
-- Create constraint ck_route_interval on model route
--
ALTER TABLE `tracker_route` ADD CONSTRAINT `ck_route_interval` CHECK ((`ended_at` IS NULL OR (`ended_at` > (`started_at`) AND `started_at` IS NOT NULL)));
--
-- Alter field route on delivery
--
-- (no-op)
--
-- Add field assignment to temperaturereading
--
ALTER TABLE `tracker_temperaturereading` ADD COLUMN `assignment_id` bigint NULL , ADD CONSTRAINT `tracker_temperaturer_assignment_id_47839c88_fk_monitorin` FOREIGN KEY (`assignment_id`) REFERENCES `monitoring_sensorassignment`(`id`);
--
-- Add field source to temperaturereading
--
ALTER TABLE `tracker_temperaturereading` ADD COLUMN `source` varchar(10) DEFAULT 'LEGACY' NOT NULL;
ALTER TABLE `tracker_temperaturereading` ALTER COLUMN `source` DROP DEFAULT;
--
-- Alter field temperature_c on temperaturereading
--
-- (no-op)
--
-- Create index ix_reading_truck_time on field(s) truck, recorded_at of model temperaturereading
--
CREATE INDEX `ix_reading_truck_time` ON `tracker_temperaturereading` (`truck_id`, `recorded_at`);
--
-- Create constraint ck_reading_temperature on model temperaturereading
--
ALTER TABLE `tracker_temperaturereading` ADD CONSTRAINT `ck_reading_temperature` CHECK ((`temperature_c` >= -100.0e0 AND `temperature_c` <= 80.0e0));
--
-- Create constraint ck_reading_source on model temperaturereading
--
ALTER TABLE `tracker_temperaturereading` ADD CONSTRAINT `ck_reading_source` CHECK (((`assignment_id` IS NULL AND `source` = 'LEGACY') OR (`assignment_id` IS NOT NULL AND `source` IN ('SIMULADA', 'SENSOR'))));
--
-- Create constraint uq_reading_assignment_time on model temperaturereading
--
ALTER TABLE `tracker_temperaturereading` ADD CONSTRAINT `uq_reading_assignment_time` UNIQUE (`assignment_id`, `recorded_at`);
--
-- Create constraint ck_alert_interval on model thermalalert
--
ALTER TABLE `tracker_thermalalert` ADD CONSTRAINT `ck_alert_interval` CHECK (`detected_at` > (`started_at`));
--
-- Create model Incident
--
CREATE TABLE `incidents_incident` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `created_at` datetime(6) NOT NULL, `updated_at` datetime(6) NOT NULL, `status` varchar(12) NOT NULL, `severity` varchar(15) NOT NULL, `started_at` datetime(6) NOT NULL, `recovered_at` datetime(6) NULL, `resolved_at` datetime(6) NULL, `active_slot` smallint UNSIGNED NULL CHECK (`active_slot` >= 0), `route_id` bigint NOT NULL, `resolved_by_id` integer NULL, CONSTRAINT `uq_route_active_incident` UNIQUE (`route_id`, `active_slot`), CONSTRAINT `ck_incident_state` CHECK (((`active_slot` = 1 AND `active_slot` IS NOT NULL AND `resolved_at` IS NULL AND `resolved_by_id` IS NULL AND `status` IN ('PENDIENTE', 'EN_ATENCION')) OR (`active_slot` IS NULL AND `recovered_at` IS NOT NULL AND `resolved_at` IS NOT NULL AND `resolved_by_id` IS NOT NULL AND `status` = 'RESUELTA'))), CONSTRAINT `ck_incident_recovery` CHECK ((`recovered_at` IS NULL OR `recovered_at` > (`started_at`))), CONSTRAINT `ck_incident_resolution` CHECK ((`resolved_at` IS NULL OR (`recovered_at` IS NOT NULL AND `resolved_at` >= (`recovered_at`)))));
--
-- Create model CorrectiveAction
--
CREATE TABLE `incidents_correctiveaction` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `kind` varchar(18) NOT NULL, `description` longtext NOT NULL, `created_at` datetime(6) NOT NULL, `actor_id` integer NOT NULL, `incident_id` bigint NOT NULL);
ALTER TABLE `incidents_incident` ADD CONSTRAINT `incidents_incident_route_id_5bc9950b_fk_tracker_route_id` FOREIGN KEY (`route_id`) REFERENCES `tracker_route` (`id`);
ALTER TABLE `incidents_incident` ADD CONSTRAINT `incidents_incident_resolved_by_id_81c9e29b_fk_auth_user_id` FOREIGN KEY (`resolved_by_id`) REFERENCES `auth_user` (`id`);
ALTER TABLE `incidents_correctiveaction` ADD CONSTRAINT `incidents_correctiveaction_actor_id_7c838a52_fk_auth_user_id` FOREIGN KEY (`actor_id`) REFERENCES `auth_user` (`id`);
ALTER TABLE `incidents_correctiveaction` ADD CONSTRAINT `incidents_corrective_incident_id_bf56b65a_fk_incidents` FOREIGN KEY (`incident_id`) REFERENCES `incidents_incident` (`id`);
--
-- Create model Session
--
CREATE TABLE `django_session` (`session_key` varchar(40) NOT NULL PRIMARY KEY, `session_data` longtext NOT NULL, `expire_date` datetime(6) NOT NULL);
CREATE INDEX `django_session_expire_date_a5c62663` ON `django_session` (`expire_date`);
--
-- Create model BlacklistedToken
--
CREATE TABLE `token_blacklist_blacklistedtoken` (`id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY, `blacklisted_at` datetime(6) NOT NULL);
--
-- Create model OutstandingToken
--
CREATE TABLE `token_blacklist_outstandingtoken` (`id` integer AUTO_INCREMENT NOT NULL PRIMARY KEY, `jti` char(32) NOT NULL UNIQUE, `token` longtext NOT NULL, `created_at` datetime(6) NOT NULL, `expires_at` datetime(6) NOT NULL, `user_id` integer NOT NULL);
--
-- Add field token to blacklistedtoken
--
ALTER TABLE `token_blacklist_blacklistedtoken` ADD COLUMN `token_id` integer NOT NULL UNIQUE , ADD CONSTRAINT `token_blacklist_blac_token_id_3cc7fe56_fk_token_bla` FOREIGN KEY (`token_id`) REFERENCES `token_blacklist_outstandingtoken`(`id`);
ALTER TABLE `token_blacklist_outstandingtoken` ADD CONSTRAINT `token_blacklist_outs_user_id_83bc629a_fk_auth_user` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);
--
-- Add field jti_hex to outstandingtoken
--
ALTER TABLE `token_blacklist_outstandingtoken` ADD COLUMN `jti_hex` varchar(255) NULL;
--
-- Raw Python operation
--
-- THIS OPERATION CANNOT BE WRITTEN AS SQL
--
-- Alter field jti_hex on outstandingtoken
--
ALTER TABLE `token_blacklist_outstandingtoken` MODIFY `jti_hex` varchar(255) NOT NULL;
ALTER TABLE `token_blacklist_outstandingtoken` ADD CONSTRAINT `token_blacklist_outstandingtoken_jti_hex_d9bdf6f7_uniq` UNIQUE (`jti_hex`);
--
-- Remove field jti from outstandingtoken
--
ALTER TABLE `token_blacklist_outstandingtoken` DROP COLUMN `jti`;
--
-- Rename field jti_hex on outstandingtoken to jti
--
ALTER TABLE `token_blacklist_outstandingtoken` RENAME COLUMN `jti_hex` TO `jti`;
--
-- Alter field created_at on outstandingtoken
--
ALTER TABLE `token_blacklist_outstandingtoken` MODIFY `created_at` datetime(6) NULL;
--
-- Alter field user on outstandingtoken
--
ALTER TABLE `token_blacklist_outstandingtoken` DROP FOREIGN KEY `token_blacklist_outs_user_id_83bc629a_fk_auth_user`;
ALTER TABLE `token_blacklist_outstandingtoken` MODIFY `user_id` integer NULL;
ALTER TABLE `token_blacklist_outstandingtoken` ADD CONSTRAINT `token_blacklist_outs_user_id_83bc629a_fk_auth_user` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);
--
-- Alter field id on blacklistedtoken
--
ALTER TABLE `token_blacklist_blacklistedtoken` MODIFY `id` bigint AUTO_INCREMENT NOT NULL;
--
-- Alter field id on outstandingtoken
--
ALTER TABLE `token_blacklist_blacklistedtoken` DROP FOREIGN KEY `token_blacklist_blacklistedtoken_token_id_3cc7fe56_fk`;
ALTER TABLE `token_blacklist_outstandingtoken` MODIFY `id` bigint AUTO_INCREMENT NOT NULL;
ALTER TABLE `token_blacklist_blacklistedtoken` MODIFY `token_id` bigint NOT NULL;
ALTER TABLE `token_blacklist_blacklistedtoken` ADD CONSTRAINT `token_blacklist_blacklistedtoken_token_id_3cc7fe56_fk` FOREIGN KEY (`token_id`) REFERENCES `token_blacklist_outstandingtoken` (`id`);
--
-- Alter field id on blacklistedtoken
--
-- (no-op)
--
-- Alter field id on outstandingtoken
--
-- (no-op)
--
-- Alter field user on outstandingtoken
--
-- (no-op)
--
-- Change Meta options on blacklistedtoken
--
-- (no-op)
--
-- Change Meta options on outstandingtoken
--
-- (no-op)
--
-- Add field incident to thermalalert
--
ALTER TABLE `tracker_thermalalert` ADD COLUMN `incident_id` bigint NULL , ADD CONSTRAINT `tracker_thermalalert_incident_id_19363eb0_fk_incidents` FOREIGN KEY (`incident_id`) REFERENCES `incidents_incident`(`id`);
--
-- Add field assignment to thermalalert
--
ALTER TABLE `tracker_thermalalert` ADD COLUMN `assignment_id` bigint NULL , ADD CONSTRAINT `tracker_thermalalert_assignment_id_050a1354_fk_monitorin` FOREIGN KEY (`assignment_id`) REFERENCES `monitoring_sensorassignment`(`id`);
--
-- Create constraint uq_incident_alert_kind on model thermalalert
--
ALTER TABLE `tracker_thermalalert` ADD CONSTRAINT `uq_incident_alert_kind` UNIQUE (`incident_id`, `kind`);
--
-- Remove constraint uq_incident_alert_kind from model thermalalert
--
CREATE INDEX `tracker_thermalalert_incident_id_19363eb0` ON `tracker_thermalalert` (`incident_id`);
ALTER TABLE `tracker_thermalalert` DROP INDEX `uq_incident_alert_kind`;
--
-- Add field recovered_at to thermalalert
--
ALTER TABLE `tracker_thermalalert` ADD COLUMN `recovered_at` datetime(6) NULL;
--
-- Raw Python operation
--
-- THIS OPERATION CANNOT BE WRITTEN AS SQL
--
-- Create constraint ck_alert_recovery on model thermalalert
--
ALTER TABLE `tracker_thermalalert` ADD CONSTRAINT `ck_alert_recovery` CHECK ((`recovered_at` IS NULL OR `recovered_at` > (`detected_at`)));
--
-- Create model OrderLine
--
CREATE TABLE `tracker_orderline` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `product` varchar(3) NOT NULL, `kg` smallint UNSIGNED NOT NULL CHECK (`kg` >= 0), `delivery_id` bigint NOT NULL, CONSTRAINT `uq_order_product` UNIQUE (`delivery_id`, `product`), CONSTRAINT `ck_order_line_kg` CHECK ((`kg` >= 1 AND `kg` <= 10000)));
ALTER TABLE `tracker_orderline` ADD CONSTRAINT `tracker_orderline_delivery_id_ae07beac_fk_tracker_delivery_id` FOREIGN KEY (`delivery_id`) REFERENCES `tracker_delivery` (`id`);
