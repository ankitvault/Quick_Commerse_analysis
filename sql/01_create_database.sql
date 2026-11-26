/* ============================================================================
   01_create_database.sql
   Creates the QuickCommerceDB database safely if it does not already exist.
   Compatible with SQL Server Management Studio (SSMS) and automated runners.
   ============================================================================ */

IF DB_ID(N'QuickCommerceDB') IS NULL
BEGIN
    CREATE DATABASE QuickCommerceDB;
    PRINT 'Database QuickCommerceDB created successfully.';
END
ELSE
BEGIN
    PRINT 'Database QuickCommerceDB already exists. No destructive changes made.';
END
GO

USE QuickCommerceDB;
GO
