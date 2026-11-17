/// <reference types="vite/client" />

// 让不接管 .vue 的 TypeScript 语言服务也能识别单文件组件模块。
// 使用 Vue (Official) / Volar 时，Volar 会提供更精确的组件类型；
// 此声明仅用于消除 IDE 中对 '*.vue' 的 TS2307 报错。
declare module '*.vue' {
  import type { DefineComponent } from 'vue'

  const component: DefineComponent<object, object, unknown>
  export default component
}
