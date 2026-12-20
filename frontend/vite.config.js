import tailwindcss from '@tailwindcss/vite'
import {defineConfig} from 'vite'
export default defineConfig({plugins:[{
 name:'enhanced-entry',
 transformIndexHtml:{order:'pre',handler:html=>html.replace('/boot.js','/main.tsx')}
},tailwindcss()]})
