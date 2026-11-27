-- 创建数据库（只需执行一次）。
-- 注意：创建数据库和创建数据表是两个步骤：
--   1. 用下面的 SQL 创建数据库（或使用已有数据库）；
--   2. 再执行 python scripts/init_db.py 创建四张表。

CREATE DATABASE IF NOT EXISTS `personal_blog`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

-- 建议为应用创建专用账号，并限制为只允许本机/内网访问。
-- 请把 '请填写强密码' 替换为真实密码，并保证与 .env 中的 MYSQL_PASSWORD 一致。
-- CREATE USER IF NOT EXISTS 'blog'@'localhost' IDENTIFIED BY '请填写强密码';
-- GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
--   ON `personal_blog`.* TO 'blog'@'localhost';
-- FLUSH PRIVILEGES;
