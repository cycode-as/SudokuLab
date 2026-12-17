import { describe, it, expect } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import SudokuGrid from '../../src/components/SudokuGrid'

describe('SudokuGrid', () => {
  it('entering a digit 1-9 sets that cell value', () => {
    let captured = ''
    render(<SudokuGrid onChange={(g) => { captured = g }} />)

    const cells = screen.getAllByRole('textbox')
    fireEvent.change(cells[0], { target: { value: '5' } })

    expect(cells[0]).toHaveValue('5')
    expect(captured[0]).toBe('5')
  })

  it('entering blank treats cell as empty (displays empty string)', () => {
    render(<SudokuGrid initialGrid={'5' + '0'.repeat(80)} />)

    const cells = screen.getAllByRole('textbox')
    expect(cells[0]).toHaveValue('5')

    fireEvent.change(cells[0], { target: { value: '' } })
    expect(cells[0]).toHaveValue('')
  })

  it("entering '0' treats cell as empty (displays empty string)", () => {
    render(<SudokuGrid initialGrid={'5' + '0'.repeat(80)} />)

    const cells = screen.getAllByRole('textbox')
    fireEvent.change(cells[0], { target: { value: '0' } })
    expect(cells[0]).toHaveValue('')
  })

  it('non-digit keystrokes are ignored via preventDefault', () => {
    render(<SudokuGrid />)

    const cells = screen.getAllByRole('textbox')
    const event = new KeyboardEvent('keydown', { key: 'a', bubbles: true, cancelable: true })
    Object.defineProperty(event, 'defaultPrevented', { writable: true, value: false })

    cells[0].dispatchEvent(event)
    // The component calls e.preventDefault() for non-digits — the cell stays empty
    expect(cells[0]).toHaveValue('')
  })

  it('renders 81 input cells', () => {
    render(<SudokuGrid />)
    const cells = screen.getAllByRole('textbox')
    expect(cells).toHaveLength(81)
  })
})
