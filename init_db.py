"""
数据库初始化脚本
创建新表并插入测试管理员账户
处理现有表的迁移（添加新列）
"""

from database import SessionLocal, engine, Base
import models, security
import sqlite3

# 1. 获取数据库连接
conn = sqlite3.connect("./cognitive_health.db")
cursor = conn.cursor()

# 2. 检查并添加缺失的列
try:
    # 检查 users 表是否有 role 列
    cursor.execute("PRAGMA table_info(users)")
    columns = cursor.fetchall()
    column_names = [col[1] for col in columns]
    
    if 'role' not in column_names:
        print("⚠️ 检测到旧数据库架构，正在迁移...")
        cursor.execute("ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'user'")
        conn.commit()
        print("✅ 已添加 role 列到 users 表")

    cursor.execute("PRAGMA table_info(users)")
    column_names = [col[1] for col in cursor.fetchall()]
    if 'real_name' not in column_names:
        cursor.execute("ALTER TABLE users ADD COLUMN real_name VARCHAR(50)")
        conn.commit()
        print("✅ 已添加 real_name 列到 users 表")
    if 'phone' not in column_names:
        cursor.execute("ALTER TABLE users ADD COLUMN phone VARCHAR(20)")
        conn.commit()
        print("✅ 已添加 phone 列到 users 表")
    
    # 检查 api_usage_logs 表是否存在
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='api_usage_logs'"
    )
    if not cursor.fetchone():
        print("⚠️ 检测到缺失 api_usage_logs 表，正在创建...")
        # 会由 SQLAlchemy 创建

except sqlite3.OperationalError as e:
    print(f"❌ 数据库迁移出错: {e}")
    
conn.close()

# 3. 使用 SQLAlchemy 创建所有表
Base.metadata.create_all(bind=engine)
print("✅ 数据库表已创建或已存在")

# 4. 创建测试管理员账户
db = SessionLocal()

try:
    # 检查管理员是否已存在
    admin = db.query(models.User).filter(models.User.username == "admin").first()
    
    if not admin:
        # 创建管理员账户
        admin_password = security.get_password_hash("admin123")
        new_admin = models.User(
            username="admin",
            hashed_password=admin_password,
            real_name="系统管理员",
            role="admin"
        )
        db.add(new_admin)
        db.commit()
        print("✅ 管理员账户已创建")
        print("   用户名: admin")
        print("   密码: admin123")
    else:
        print("⚠️ 管理员账户已存在")
        # 如果管理员存在但 role 不是 admin，更新为 admin
        if admin.role != "admin":
            admin.role = "admin"
            db.commit()
            print("✅ 已将现有用户更新为管理员角色")

finally:
    db.close()

print("\n🎉 数据库初始化完成！")

