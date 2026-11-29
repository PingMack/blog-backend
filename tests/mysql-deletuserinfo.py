from sshtunnel import SSHTunnelForwarder
import pymysql

# 1. 建立 SSH 隧道
with SSHTunnelForwarder(
    ('47.98.124.221', 22),
    ssh_username='root',
    ssh_pkey=r'C:\Users\你的用户名\.ssh\id_rsa',
    remote_bind_address=('127.0.0.1', 3306),
    local_bind_address=('127.0.0.1', 13306)
) as tunnel:

    # 2. 连接 MySQL
    conn = pymysql.connect(
        host='127.0.0.1',
        port=13306,
        user='blog',
        password='你的数据库密码',
        database='personal_blog',
        charset='utf8mb4'
    )

    try:
        with conn.cursor() as cursor:
            # 3. 查询文章
            cursor.execute(
                "SELECT id, title FROM blog_article LIMIT 10"
            )

            for row in cursor.fetchall():
                print(row)

    finally:
        conn.close()