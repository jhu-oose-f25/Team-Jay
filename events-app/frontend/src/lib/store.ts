import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { FilterParams, DatePreset, CategorySlug } from './types';

interface FilterStore extends FilterParams {
  setDatePreset: (preset: DatePreset) => void;
  setCategories: (categories: CategorySlug[]) => void;
  setDistance: (distance: 5 | 10 | 25 | 50 | null) => void;
  setCoords: (coords: { lat: number; lng: number } | null) => void;
  setPage: (page: number) => void;
  resetFilters: () => void;
  updateFromUrl: (searchParams: URLSearchParams) => void;
  toUrlParams: () => URLSearchParams;
}

const defaultState: FilterParams = {
  datePreset: 'all',
  categories: [],
  distance: null,
  coords: null,
  page: 1
};

export const useFilterStore = create<FilterStore>()(
  persist(
    (set, get) => ({
      ...defaultState,
      
      setDatePreset: (preset) => set({ datePreset: preset, page: 1 }),
      setCategories: (categories) => set({ categories, page: 1 }),
      setDistance: (distance) => set({ distance, page: 1 }),
      setCoords: (coords) => set({ coords, page: 1 }),
      setPage: (page) => set({ page }),
      
      resetFilters: () => set({ ...defaultState }),
      
      updateFromUrl: (searchParams) => {
        const newState: Partial<FilterParams> = { page: 1 };
        
        // Parse date preset
        const datePreset = searchParams.get('datePreset') as DatePreset;
        if (datePreset && ['all', 'today', 'weekend', 'next7'].includes(datePreset)) {
          newState.datePreset = datePreset;
        }
        
        // Parse categories
        const categoriesParam = searchParams.get('categories');
        if (categoriesParam) {
          newState.categories = categoriesParam.split(',').filter((cat): cat is CategorySlug => 
            ['music', 'arts', 'volunteering', 'tech', 'social', 'outdoors'].includes(cat)
          );
        }
        
        // Parse distance
        const distanceParam = searchParams.get('distance');
        if (distanceParam) {
          const distance = parseInt(distanceParam);
          if ([5, 10, 25, 50].includes(distance)) {
            newState.distance = distance as 5 | 10 | 25 | 50;
          }
        }
        
        // Parse coords
        const lat = searchParams.get('lat');
        const lng = searchParams.get('lng');
        if (lat && lng) {
          newState.coords = { lat: parseFloat(lat), lng: parseFloat(lng) };
        }
        
        set(newState);
      },
      
      toUrlParams: () => {
        const state = get();
        const params = new URLSearchParams();
        
        if (state.datePreset !== 'all') {
          params.set('datePreset', state.datePreset);
        }
        
        if (state.categories.length > 0) {
          params.set('categories', state.categories.join(','));
        }
        
        if (state.distance) {
          params.set('distance', state.distance.toString());
        }
        
        if (state.coords) {
          params.set('lat', state.coords.lat.toString());
          params.set('lng', state.coords.lng.toString());
        }
        
        return params;
      }
    }),
    {
      name: 'event-filters',
      partialize: (state) => ({
        datePreset: state.datePreset,
        categories: state.categories,
        distance: state.distance,
        coords: state.coords
      })
    }
  )
);
