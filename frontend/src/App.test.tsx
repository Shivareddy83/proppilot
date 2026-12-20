import { render, screen } from '@testing-library/react';
import { expect, test } from 'vitest';
import App from './App';

test('home renders core positioning', () => {
  render(<App />);

  expect(
    screen.getByText(/Turn Every Property Enquiry/i),
  ).toBeInTheDocument();

  expect(
    screen.getByText(/Watch an enquiry become a qualified lead/i),
  ).toBeInTheDocument();
});
