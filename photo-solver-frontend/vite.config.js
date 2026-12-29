import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  // 后端地址：默认 http://localhost:8001，可在 .env 中通过 VITE_API_TARGET 覆盖
  const apiTarget = env.VITE_API_TARGET || 'http://localhost:8001'

  return {
    plugins: [vue()],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    server: {
      // 端口被占用时自动尝试下一个端口（如 5174、5175…），不要把 host 设为 true 以外的值
      port: 5173,
      strictPort: false,
      proxy: {
        // 若后端返回相对路径的图片地址（如 /static/xxx.jpg、/uploads/xxx.jpg），开发环境同样转发到后端
        '/static': {
          target: apiTarget,
          changeOrigin: true,
        },
        '/uploads': {
          target: apiTarget,
          changeOrigin: true,
        },
        '/api': {
          target: apiTarget,
          changeOrigin: true,
          ws: false,
          // SSE 流式接口：禁止代理缓冲 / 压缩，保持长连接
          configure: (proxy) => {
            proxy.on('proxyReq', (proxyReq, req) => {
              if (String(req.headers.accept || '').includes('text/event-stream')) {
                proxyReq.setHeader('Cache-Control', 'no-cache')
                proxyReq.setHeader('X-Accel-Buffering', 'no')
              }
            })
            proxy.on('proxyRes', (proxyRes) => {
              if (String(proxyRes.headers['content-type'] || '').includes('text/event-stream')) {
                // 禁止任何缓冲，确保 token 实时推送
                proxyRes.headers['cache-control'] = 'no-cache, no-transform'
                proxyRes.headers['x-accel-buffering'] = 'no'
              }
            })
          },
        },
      },
    },
    build: {
      chunkSizeWarningLimit: 1500,
    },
  }
})
