require('@testing-library/jest-dom');

// Mock fetch globally
global.fetch = jest.fn((url, options) => {
  // Mock API responses
  if (typeof url === 'string' && url.includes('/interests')) {
    return Promise.resolve({
      ok: true,
      json: async () => [
        { id: '1', slug: 'music', name: 'Music', description: 'Music events', icon: '🎵' },
        { id: '2', slug: 'arts', name: 'Arts & Theatre', description: 'Arts events', icon: '🎭' },
        { id: '3', slug: 'tech', name: 'Tech', description: 'Tech events', icon: '💻' },
        { id: '4', slug: 'social', name: 'Social', description: 'Social events', icon: '🗣️' },
        { id: '5', slug: 'outdoors', name: 'Outdoors', description: 'Outdoor events', icon: '🌲' },
        { id: '6', slug: 'volunteering', name: 'Volunteering', description: 'Volunteer events', icon: '🤝' },
      ],
    });
  }
  if (typeof url === 'string' && url.includes('/profiles')) {
    return Promise.resolve({
      ok: true,
      json: async () => ({ id: 'test-profile-id' }),
    });
  }
  return Promise.resolve({
    ok: true,
    json: async () => ({}),
  });
});

// Mock Next.js router
jest.mock('next/navigation', () => ({
  useRouter() {
    return {
      push: jest.fn(),
      replace: jest.fn(),
      prefetch: jest.fn(),
      back: jest.fn(),
    };
  },
  useSearchParams() {
    return new URLSearchParams();
  },
  usePathname() {
    return '';
  },
}));

// Mock Next.js image
jest.mock('next/image', () => ({
  __esModule: true,
  default: (props) => {
    // eslint-disable-next-line jsx-a11y/alt-text
    const React = require('react');
    return React.createElement('img', props);
  },
}));

