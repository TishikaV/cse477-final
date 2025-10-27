CREATE TABLE IF NOT EXISTS institutions (
  inst_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL COMMENT 'Institution name',
  degree VARCHAR(255) NOT NULL COMMENT 'Degree or qualification',
  location VARCHAR(255) NOT NULL COMMENT 'Institution location',
  graduation_date VARCHAR(50) NOT NULL COMMENT 'Graduation or completion date'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
