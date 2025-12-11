'use client';

import { useState, useEffect } from 'react';
import { useProfile } from '@/contexts/profile-context';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Slider } from '@/components/ui/slider';
import { Checkbox } from '@/components/ui/checkbox';
import { Loader2, Save, RefreshCw } from 'lucide-react';

interface InterestPreference {
  slug?: string;
  id: string;
  name: string;
  weight: number;
  selected: boolean;
}

interface InterestsPickerProps {
  onSaveSuccess?: () => void;
}

export function InterestsPicker({ onSaveSuccess }: InterestsPickerProps = {}) {
  const { interests, userInterests, isLoading, error, updateInterests, profileId } = useProfile();
  const [preferences, setPreferences] = useState<InterestPreference[]>([]);
  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [hasChanges, setHasChanges] = useState(false);

  // Initialize preferences from available interests and user preferences
  useEffect(() => {
    if (interests.length > 0) {
      const userInterestMap = new Map<string, (typeof userInterests)[number]>();
      userInterests.forEach(ui => {
        if (ui.id) {
          userInterestMap.set(ui.id, ui);
        }
        if (ui.slug) {
          userInterestMap.set(ui.slug, ui);
        }
      });

      const initialPreferences: InterestPreference[] = interests.map(interest => {
        const userInterest =
          userInterestMap.get(interest.id) ??
          (interest.slug ? userInterestMap.get(interest.slug) : undefined);
        return {
          slug: interest.slug,
          id: interest.id,
          name: interest.name,
          weight: userInterest?.weight || 0,
          selected: (userInterest?.weight || 0) > 0
        };
      });

      setPreferences(initialPreferences);
    }
  }, [interests, userInterests]);

  const handleWeightChange = (id: string, weight: number[]) => {
    setPreferences(prev => prev.map(p => 
      p.id === id 
        ? { ...p, weight: weight[0], selected: weight[0] > 0 }
        : p
    ));
    setHasChanges(true);
  };

  const handleToggle = (id: string, checked: boolean) => {
    setPreferences(prev => prev.map(p => 
      p.id === id 
        ? { ...p, selected: checked, weight: checked ? Math.max(0.5, p.weight) : 0 }
        : p
    ));
    setHasChanges(true);
  };

  const handleSave = async () => {
    try {
      setIsSaving(true);
      setSaveError(null);

      const allPreferences = preferences
        .filter(p => p.slug || p.id)
        .map(p => ({
          slug: p.slug ?? undefined,
          id: p.id,
          weight: p.selected && p.weight > 0 ? p.weight : 0
        }));

      await updateInterests(allPreferences);
      setHasChanges(false);
      
      // Mark that user has set interests and seen the picker
      if (profileId) {
        localStorage.setItem(`interests_picker_seen_${profileId}`, 'true');
      }
      
      // Call success callback if provided
      if (onSaveSuccess) {
        onSaveSuccess();
      }
    } catch {
      setSaveError('Failed to save preferences. Please try again.');
    } finally {
      setIsSaving(false);
    }
  };

  const handleReset = () => {
    const userInterestMap = new Map<string, (typeof userInterests)[number]>();
    userInterests.forEach(ui => {
      if (ui.id) {
        userInterestMap.set(ui.id, ui);
      }
      if (ui.slug) {
        userInterestMap.set(ui.slug, ui);
      }
    });
    setPreferences(prev => prev.map(p => {
      const userInterest =
        userInterestMap.get(p.id) ??
        (p.slug ? userInterestMap.get(p.slug) : undefined);
      return {
        ...p,
        weight: userInterest?.weight || 0,
        selected: (userInterest?.weight || 0) > 0
      };
    }));
    setHasChanges(false);
    setSaveError(null);
  };

  if (isLoading) {
    return (
      <Card className="w-full max-w-4xl mx-auto">
        <CardContent className="flex items-center justify-center py-8">
          <Loader2 className="h-6 w-6 animate-spin mr-2" />
          <span>Loading your interests...</span>
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className="w-full max-w-4xl mx-auto">
        <CardContent className="py-8">
          <div className="text-center text-red-600">
            <p>{error}</p>
            <Button 
              onClick={() => window.location.reload()} 
              variant="outline" 
              className="mt-4"
            >
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh Page
            </Button>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="w-full max-w-4xl mx-auto">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <span>Your Interests</span>
          {hasChanges && (
            <Badge variant="secondary" className="text-xs">
              Unsaved changes
            </Badge>
          )}
        </CardTitle>
        <CardDescription>
          Select your interests and adjust their importance to get personalized event recommendations.
        </CardDescription>
      </CardHeader>
      
      <CardContent className="space-y-6">
        {saveError && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-md text-red-700 text-sm">
            {saveError}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {preferences.map((preference) => (
            <div key={preference.id} className="space-y-3 p-4 border rounded-lg">
              <div className="flex items-center space-x-3">
                <Checkbox
                  id={preference.id}
                  checked={preference.selected}
                  onCheckedChange={(checked) => handleToggle(preference.id, checked as boolean)}
                />
                <label 
                  htmlFor={preference.id}
                  className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 cursor-pointer"
                >
                  {preference.name}
                </label>
              </div>
              
              {preference.selected && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                    <span>Interest Level</span>
                    <span>{Math.round(preference.weight * 100)}%</span>
                  </div>
                  <Slider
                    value={[preference.weight]}
                    onValueChange={(value) => handleWeightChange(preference.id, value)}
                    min={0}
                    max={1}
                    step={0.1}
                    className="w-full"
                  />
                  <div className="flex justify-between text-xs text-muted-foreground">
                    <span>Low</span>
                    <span>High</span>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>

        <div className="flex items-center justify-between pt-4 border-t">
          <div className="text-sm text-muted-foreground">
            {preferences.filter(p => p.selected).length} interests selected
          </div>
          
          <div className="flex gap-2">
            {hasChanges && (
              <Button 
                onClick={handleReset} 
                variant="outline" 
                size="sm"
              >
                Reset
              </Button>
            )}
            <Button 
              onClick={handleSave} 
              disabled={isSaving || !hasChanges}
              size="sm"
            >
              {isSaving ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  <Save className="h-4 w-4 mr-2" />
                  Save Preferences
                </>
              )}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
