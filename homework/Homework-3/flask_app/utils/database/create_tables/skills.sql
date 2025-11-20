CREATE TABLE IF NOT EXISTS skills (
    skill_id      INT AUTO_INCREMENT PRIMARY KEY,
    experience_id INT NOT NULL,
    name          VARCHAR(255) NOT NULL,
    skill_level   INT NOT NULL,  -- 1 (worst) to 10 (best)
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_skills_experiences
        FOREIGN KEY (experience_id)
        REFERENCES experiences(experience_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARSET=latin1
  COMMENT='Skills associated with each experience (e.g., Python, SQL, Flask)';
