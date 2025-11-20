CREATE TABLE IF NOT EXISTS institutions (
    institution_id INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(255) NOT NULL,
    department     VARCHAR(255),
    address        VARCHAR(255),
    city           VARCHAR(255),
    state          VARCHAR(100),
    zip            VARCHAR(20),
    type           VARCHAR(100),
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT institutions_name_dept UNIQUE (name, department)
) ENGINE=InnoDB
  DEFAULT CHARSET=latin1
  COMMENT='Institutions used in the resume (universities, companies, etc.)';
