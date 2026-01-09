# BidBrain 最小成本部署方案

> 0元上线方案 + 30元/月稳定方案

---

## 方案A: 完全免费部署 (推荐测试用)

### 服务商选择

| 服务 | 用途 | 免费额度 |
|------|------|----------|
| **Cloudflare Pages** | 前端托管 | 无限流量 |
| **Render.com** | 后端API | 750小时/月 |
| **Supabase** | PostgreSQL | 500MB永久免费 |

### 步骤1: 部署前端 (3分钟)

```bash
# 1. 安装 Wrangler CLI
npm install -g wrangler

# 2. 登录 Cloudflare
wrangler login

# 3. 部署前端
cd /Users/mac/PycharmProjects/test
wrangler pages publish . --project-name=bidbrain
```

部署后访问: `https://bidbrain.pages.dev`

### 步骤2: 部署后端 (5分钟)

**2.1 Fork代码到GitHub**

```bash
# 1. 在GitHub创建新仓库 bidbrain
# 2. 推送代码
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/bidbrain.git
git push -u origin main
```

**2.2 在Render.com部署**

1. 访问 https://render.com
2. 用GitHub登录
3. 点击 "New +" → "Web Service"
4. 连接GitHub仓库
5. 配置:
   - **Build Command**: `pip install -r backend/requirements-deploy.txt`
   - **Start Command**: `cd backend && uvicorn main_v2_2:app --host 0.0.0.0 --port $PORT`
   - **Root Directory**: `backend`

6. 部署后访问: `https://bidbrain-api.onrender.com`

### 步骤3: 配置数据库 (5分钟)

**使用 Supabase (永久免费)**

1. 访问 https://supabase.com
2. 创建新项目
3. 获取数据库连接字符串
4. 在Render中添加环境变量:
   ```
   DATABASE_URL=postgresql://postgres:[YOUR-PASSWORD]@db.[PROJECT-REF].supabase.co:5432/postgres
   ```
5. 运行初始化脚本

### 步骤4: 更新前端API地址

在 `web-test.html` 中修改:
```javascript
const API_BASE_URL = 'https://bidbrain-api.onrender.com';
```

重新部署前端即可。

---

## 方案B: 稳定低成本方案 (推荐生产用)

### 腾讯云轻量应用服务器

| 配置 | 价格 | 性能 |
|------|------|------|
| 1核2GB | ¥24/月 | 适合1000 DAU |
| 2核4GB | ¥54/月 | 适合5000 DAU |

### 一键部署脚本

```bash
#!/bin/bash
# deploy.sh - 在服务器上运行

# 1. 安装依赖
apt update
apt install -y python3 python3-pip postgresql nginx

# 2. 克隆代码
git clone https://github.com/YOUR_USERNAME/bidbrain.git
cd bidbrain/backend

# 3. 安装Python依赖
pip3 install -r requirements-deploy.txt

# 4. 初始化数据库
python3 scripts/init_db.py

# 5. 配置systemd服务
cat > /etc/systemd/system/bidbrain.service <<EOF
[Unit]
Description=BidBrain API
After=network.target

[Service]
User=root
WorkingDirectory=/root/bidbrain/backend
ExecStart=/usr/bin/python3 -m uvicorn main_v2_2:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# 6. 启动服务
systemctl enable bidbrain
systemctl start bidbrain

# 7. 配置Nginx反向代理
cat > /etc/nginx/sites-available/bidbrain <<EOF
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }

    location /static {
        alias /root/bidbrain;
    }
}
EOF

ln -s /etc/nginx/sites-available/bidbrain /etc/nginx/sites-enabled/
nginx -t && systemctl restart nginx

echo "部署完成! 访问 http://your-server-ip"
```

---

## 成本对比

### 方案A (免费) - 年度成本: ¥0
- 前端: Cloudflare Pages ¥0
- 后端: Render Free ¥0
- 数据库: Supabase Free ¥0
- 域名: 可选 ¥0 (用子域名)

**限制**:
- Render免费版会休眠 (15分钟无请求)
- 冷启动需30秒
- 适合测试/个人项目

### 方案B (稳定) - 年度成本: ¥288
- 服务器: 腾讯云 ¥24/月
- 带宽: 免费送
- 数据库: 自建PostgreSQL ¥0

**优势**:
- 永不休眠
- 完全控制
- 可扩展

---

## 部署检查清单

### 部署前
- [ ] 代码已推送到GitHub
- [ ] 环境变量已配置 (SECRET_KEY)
- [ ] 数据库连接字符串已准备

### 部署后
- [ ] 后端健康检查: `curl https://your-api.com/health`
- [ ] 前端可访问
- [ ] 用户注册功能正常
- [ ] 搜索功能正常
- [ ] 推荐功能正常

---

## 域名配置 (可选)

### 使用免费域名
- **Freenom**: .tk, .ml, .ga 等免费域名
- **EU.org**: 免费子域名

### 配置DNS
```
A记录: api.yourdomain.com → Render服务器IP
CNAME: www.yourdomain.com → Cloudflare Pages
```

---

## 监控和日志

### 免费监控
- **UptimeRobot**: 监控服务可用性
- **Sentry**: 错误追踪 (免费5000事件/月)
- **Logtail**: 日志收集

### 添加健康检查端点
```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }
```

---

## 下一步优化

1. **CDN加速**: 使用Cloudflare CDN
2. **缓存**: 添加Redis缓存
3. **备份**: 自动数据库备份
4. **HTTPS**: 免费Let's Encrypt证书
5. **CI/CD**: GitHub Actions自动部署

---

## 快速命令参考

```bash
# 本地测试
cd backend && python3 main_v2_2.py

# 查看日志
tail -f /var/log/bidbrain.log

# 重启服务
systemctl restart bidbrain

# 数据库备份
pg_dump bidbrain > backup_$(date +%Y%m%d).sql

# Git部署
git add . && git commit -m "Update" && git push
```

---

**推荐**: 先用方案A测试上线，验证产品后再升级到方案B。

有问题随时咨询!
