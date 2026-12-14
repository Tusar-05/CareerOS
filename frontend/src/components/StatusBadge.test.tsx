import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { StatusBadge } from './StatusBadge'

describe('StatusBadge', () => {
  it('renders UNKNOWN and CONFIRMED_GAP as distinct labels', () => {
    const { rerender } = render(<StatusBadge status="UNKNOWN" />)
    expect(screen.getByText('UNKNOWN')).toBeTruthy()
    expect(screen.queryByText('CONFIRMED_GAP')).toBeNull()

    rerender(<StatusBadge status="CONFIRMED_GAP" />)
    expect(screen.getByText('CONFIRMED_GAP')).toBeTruthy()
    expect(screen.queryByText('UNKNOWN')).toBeNull()
  })

  it('flags hypothetical skills without changing the status label', () => {
    render(<StatusBadge status="ASSESSED" hypothetical />)
    expect(screen.getByText('ASSESSED')).toBeTruthy()
    expect(screen.getByText('HYPOTHETICAL')).toBeTruthy()
  })
})
