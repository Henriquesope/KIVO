import { expect, it } from 'vitest'
import { dataCombinada, emReais, lerReais, mesesAPartirDe } from './formatar'

it('lê valores do jeito que as pessoas escrevem', () => {
  expect(['3.500,00', '3500', 'R$ 3500,5', '3500.50', '3.500', '1.234.567,89'].map(lerReais)).toEqual([
    3500, 3500, 3500.5, 3500.5, 3500, 1234567.89,
  ])
})

it('separa vazio de inválido', () => {
  expect(['', '  ', '0'].map(lerReais)).toEqual([null, null, null])
  expect(['abc', '3,5,0', '-10', '3.50.0'].map(lerReais)).toEqual([undefined, undefined, undefined, undefined])
})

it('o que é mostrado volta igual', () => {
  expect(lerReais(emReais(6200.5))).toBe(6200.5)
  expect(emReais(null)).toBe('')
})

it('mostra só o mês ou o dia certo', () => {
  expect(dataCombinada('2027-01')).toBe('janeiro de 2027')
  expect(dataCombinada('2027-01-15')).toBe('15/01/2027')
})

it('os meses atravessam a virada do ano, mesmo no dia 31', () => {
  expect(mesesAPartirDe(new Date(2026, 11, 31), -1, 4)).toEqual(['2026-11', '2026-12', '2027-01', '2027-02'])
})
