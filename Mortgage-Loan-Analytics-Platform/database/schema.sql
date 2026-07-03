-- =====================================================================
-- Mortgage Loan Analytics Platform - Star Schema (PostgreSQL/MySQL compatible)
-- =====================================================================

-- ---------------------------------------------------------------------
-- DIMENSION: Dim_Customer
-- ---------------------------------------------------------------------
CREATE TABLE Dim_Customer (
    Customer_Key            INT PRIMARY KEY AUTO_INCREMENT,
    Customer_Age            INT,
    Customer_Age_Group      VARCHAR(20),
    Customer_Gender         VARCHAR(10),
    Customer_Education      VARCHAR(20),
    Annual_Income           DECIMAL(14,2),
    Income_Category         VARCHAR(20),
    Employment_Experience   INT,
    Home_Ownership          VARCHAR(20),
    Previous_Loan_Defaults  VARCHAR(5)
);

-- ---------------------------------------------------------------------
-- DIMENSION: Dim_Loan
-- ---------------------------------------------------------------------
CREATE TABLE Dim_Loan (
    Loan_Key                INT PRIMARY KEY AUTO_INCREMENT,
    Loan_Type               VARCHAR(30),
    Loan_Amount             DECIMAL(14,2),
    Loan_Size_Category      VARCHAR(20),
    Interest_Rate           DECIMAL(5,2),
    Loan_to_Income_Ratio    DECIMAL(6,3),
    Credit_History_Length   INT,
    Credit_Score            INT,
    Credit_Risk_Category    VARCHAR(20)
);

-- ---------------------------------------------------------------------
-- DIMENSION: Dim_Date  (one row per calendar date in dataset range)
-- ---------------------------------------------------------------------
CREATE TABLE Dim_Date (
    Date_Key                INT PRIMARY KEY,        -- format YYYYMMDD
    Full_Date                DATE,
    Day                      INT,
    Month                    INT,
    Month_Name               VARCHAR(15),
    Quarter                  INT,
    Year                     INT,
    Application_Month        VARCHAR(7)              -- YYYY-MM
);

-- ---------------------------------------------------------------------
-- DIMENSION: Dim_Property (placeholder for future enrichment;
-- currently derived from Loan_Type = HOMEIMPROVEMENT / mortgage context)
-- ---------------------------------------------------------------------
CREATE TABLE Dim_Property (
    Property_Key             INT PRIMARY KEY AUTO_INCREMENT,
    Property_Related_Loan    VARCHAR(30)             -- e.g. HOMEIMPROVEMENT flag
);

-- ---------------------------------------------------------------------
-- DIMENSION: Dim_Employment
-- ---------------------------------------------------------------------
CREATE TABLE Dim_Employment (
    Employment_Key            INT PRIMARY KEY AUTO_INCREMENT,
    Employment_Experience      INT,
    Experience_Band             VARCHAR(20)            -- derived band (0-2,3-5,6-10,10+)
);

-- ---------------------------------------------------------------------
-- DIMENSION: Dim_Channel
-- ---------------------------------------------------------------------
CREATE TABLE Dim_Channel (
    Channel_Key                INT PRIMARY KEY AUTO_INCREMENT,
    Application_Platform        VARCHAR(20)            -- Branch / Mobile App / Website
);

-- ---------------------------------------------------------------------
-- DIMENSION: Dim_Location (not present as explicit column in source data;
-- kept for star-schema completeness / future regional enrichment)
-- ---------------------------------------------------------------------
CREATE TABLE Dim_Location (
    Location_Key                INT PRIMARY KEY AUTO_INCREMENT,
    Region                       VARCHAR(50) DEFAULT 'Not Available'
);

-- ---------------------------------------------------------------------
-- FACT: Fact_Loan_Application
-- ---------------------------------------------------------------------
CREATE TABLE Fact_Loan_Application (
    Application_ID            VARCHAR(20) PRIMARY KEY,
    Customer_Key               INT,
    Loan_Key                   INT,
    Employment_Key              INT,
    Channel_Key                 INT,
    Property_Key                 INT,
    Location_Key                  INT,
    Application_Date_Key           INT,
    Verification_Date_Key           INT,
    Approval_Date_Key                INT,
    Processing_Days              INT,
    Processing_Duration_Category  VARCHAR(20),
    Application_Stage             VARCHAR(30),
    Approval_Status               TINYINT,         -- 1 = Approved, 0 = Not Approved
    Fraud_Flag                    TINYINT DEFAULT 0,

    FOREIGN KEY (Customer_Key)        REFERENCES Dim_Customer(Customer_Key),
    FOREIGN KEY (Loan_Key)            REFERENCES Dim_Loan(Loan_Key),
    FOREIGN KEY (Employment_Key)      REFERENCES Dim_Employment(Employment_Key),
    FOREIGN KEY (Channel_Key)         REFERENCES Dim_Channel(Channel_Key),
    FOREIGN KEY (Property_Key)        REFERENCES Dim_Property(Property_Key),
    FOREIGN KEY (Location_Key)        REFERENCES Dim_Location(Location_Key),
    FOREIGN KEY (Application_Date_Key)  REFERENCES Dim_Date(Date_Key),
    FOREIGN KEY (Verification_Date_Key) REFERENCES Dim_Date(Date_Key),
    FOREIGN KEY (Approval_Date_Key)     REFERENCES Dim_Date(Date_Key)
);

-- ---------------------------------------------------------------------
-- Helpful indexes
-- ---------------------------------------------------------------------
CREATE INDEX idx_fact_approval_status ON Fact_Loan_Application(Approval_Status);
CREATE INDEX idx_fact_app_date ON Fact_Loan_Application(Application_Date_Key);
CREATE INDEX idx_fact_channel ON Fact_Loan_Application(Channel_Key);
