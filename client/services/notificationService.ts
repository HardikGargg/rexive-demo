import { supabase } from './supabaseClient';
import { apiFetch } from './api';
import type { Notification } from '../types';

export const fetchNotifications = async (userId: number): Promise<Notification[]> => {
  const { data, error } = await supabase
    .from('notification')
    .select('*')
    .eq('user_id', userId)
    .order('created_at', { ascending: false });

  if (error) return [];
  return data as Notification[];
};

export const markAllRead = async (userId: number): Promise<void> => {
  await supabase
    .from('notification')
    .update({ is_read: true })
    .eq('user_id', userId);
};

export const subscribeToNotifications = (
  userId: number,
  onNew: (notification: Notification) => void,
) => {
  return supabase
    .channel(`notification-channel-${userId}`)
    .on('postgres_changes', {
      event: 'INSERT',
      schema: 'public',
      table: 'notification',
      filter: `user_id=eq.${userId}`,
    }, (payload: any) => onNew(payload.new as Notification))
    .subscribe();
};
