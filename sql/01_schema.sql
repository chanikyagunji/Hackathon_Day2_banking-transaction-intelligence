-- Mission 02: database, tables, keys, constraints, indexes (MySQL 8 / MariaDB 10.6+)
-- WARNING: drops and recreates the tables below.
CREATE DATABASE IF NOT EXISTS Banking_Transaction_System;
USE Banking_Transaction_System;

DROP TABLE IF EXISTS Transactions, Accounts, Branches, Customers,
                     Rejected_Transactions, City_Locations, Etl_Checkpoint;

CREATE TABLE Customers (
  customer_id       VARCHAR(10) PRIMARY KEY,
  customer_name     VARCHAR(100) NOT NULL,
  email             VARCHAR(150),
  phone_number      VARCHAR(20),
  city              VARCHAR(50),
  state             VARCHAR(50),
  registration_date DATE
);

CREATE TABLE Branches (
  branch_id      VARCHAR(10) PRIMARY KEY,
  branch_name    VARCHAR(100) NOT NULL UNIQUE,
  city           VARCHAR(50),
  state          VARCHAR(50),
  branch_manager VARCHAR(100)
);

CREATE TABLE Accounts (
  account_id        VARCHAR(10) PRIMARY KEY,
  customer_id       VARCHAR(10) NULL,  -- NULL = missing reference in source
  account_type      ENUM('Savings','Current') NOT NULL,
  branch_id         VARCHAR(10) NULL,
  account_open_date DATE,
  account_status    ENUM('Active','Inactive','Blocked') NOT NULL,
  available_balance DECIMAL(15,2),
  FOREIGN KEY (customer_id) REFERENCES Customers(customer_id),
  FOREIGN KEY (branch_id) REFERENCES Branches(branch_id)
);

CREATE TABLE Transactions (
  transaction_id       VARCHAR(20) PRIMARY KEY,  -- blocks duplicate loading
  account_id           VARCHAR(10) NOT NULL,
  transaction_date     DATE NOT NULL,
  transaction_time     TIME NOT NULL,
  transaction_type     ENUM('Credit','Debit') NOT NULL,
  transaction_amount   DECIMAL(15,2) NOT NULL CHECK (transaction_amount > 0),
  transaction_mode     ENUM('UPI','ATM','NEFT','IMPS','Card') NOT NULL,
  merchant_name        VARCHAR(100),
  transaction_location VARCHAR(100),
  transaction_status   ENUM('Success','Failed','Pending') NOT NULL,
  is_reversal          BOOLEAN NOT NULL DEFAULT FALSE,
  FOREIGN KEY (account_id) REFERENCES Accounts(account_id),
  INDEX idx_account_time (account_id, transaction_date, transaction_time),
  INDEX idx_date (transaction_date),
  INDEX idx_status (transaction_status, account_id)
);

CREATE TABLE Rejected_Transactions (  -- kept for audit, never deleted
  source_row         INT PRIMARY KEY,
  transaction_id     VARCHAR(50),
  account_id         VARCHAR(50),
  transaction_date   VARCHAR(50),
  transaction_time   VARCHAR(50),
  transaction_type   VARCHAR(50),
  transaction_amount VARCHAR(50),
  transaction_mode   VARCHAR(50),
  merchant_name      VARCHAR(100),
  transaction_location VARCHAR(100),
  transaction_status VARCHAR(50),
  record_class       VARCHAR(20),
  issue              VARCHAR(200)
);

CREATE TABLE City_Locations (
  city VARCHAR(50) PRIMARY KEY,
  latitude DOUBLE NOT NULL,
  longitude DOUBLE NOT NULL
);

CREATE TABLE Etl_Checkpoint (
  file_hash CHAR(64) PRIMARY KEY,
  rows_loaded INT NOT NULL,
  last_transaction_id VARCHAR(20),
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
