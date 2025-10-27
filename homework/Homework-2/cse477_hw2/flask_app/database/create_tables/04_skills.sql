CREATE TABLE IF NOT EXISTS skills (
  skill_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  experience_id INT NOT NULL,
  FOREIGN KEY (experience_id) REFERENCES experiences(experience_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
