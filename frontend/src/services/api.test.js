import {test,expect} from 'vitest'
import {money,percent} from './api'
test('formats revenue and declines',()=>{
 expect(money(1000)).toBe('$1,000')
 expect(money(-300)).toBe('-$300')
 expect(percent(-30)).toBe('-30%')
})
test('distinguishes missing and zero',()=>{
 expect(percent(null)).toBe('—')
 expect(money(0)).toBe('$0')
})
