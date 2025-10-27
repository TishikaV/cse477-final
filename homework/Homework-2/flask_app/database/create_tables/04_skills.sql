CREATE TABLE IF NOT EXISTS skills (
    skill_id INT AUTO_INCREMENT PRIMARY KEY,
    experience_id INT,
    name VARCHAR(255),
    skill_level INT,
    FOREIGN KEY (experience_id) REFERENCES experiences(experience_id)
);