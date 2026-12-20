// @vitest-environment jsdom
import {expect,test} from 'vitest'
import {fmt} from './workspace.js'
test('unknown is distinct from measured zero',()=>{
 expect(fmt(null,'m')).toBe('—')
 expect(fmt(0,'m')).toBe('0 m')
})
test('precision is reduced only for display',()=>expect(fmt(1.23456,'m')).toBe('1.235 m'))
