<template>
  <div class="notfound">
    <div class="nf-card">
      <span class="nf-code">404</span>
      <h1>页面走丢了</h1>
      <p>你访问的页面不存在，或者已经被移动。</p>
      <div class="nf-actions">
        <el-button type="primary" round size="large" @click="$router.push('/')">
          回到书签首页
        </el-button>
        <el-button round size="large" @click="$router.back()">返回上一页</el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.notfound {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  background: radial-gradient(700px 400px at 50% 10%, rgba(56, 189, 248, 0.14), transparent 70%),
    #eef2f7;
}
.nf-card {
  text-align: center;
  background: #fff;
  border: 1px solid #e6ebf2;
  border-radius: 24px;
  padding: 48px 54px;
  box-shadow: 0 24px 60px rgba(15, 23, 42, 0.08);
  max-width: 460px;
}
.nf-code {
  font-size: 72px;
  font-weight: 900;
  letter-spacing: -4px;
  background: linear-gradient(135deg, #38bdf8, var(--accent));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  line-height: 1;
}
h1 {
  margin: 14px 0 6px;
  font-size: 24px;
  color: #0f172a;
}
p {
  margin: 0 0 24px;
  color: #94a3b8;
  font-size: 13px;
}
.nf-actions {
  display: flex;
  gap: 10px;
  justify-content: center;
  flex-wrap: wrap;
}
</style>
