import { Redirect } from 'expo-router';
import { useAuthStore } from '@/shared/store/authStore';

export default function Index() {
  const isLoggedIn = useAuthStore((s) => s.isLoggedIn);
  return <Redirect href={isLoggedIn ? '/analyses' : '/login'} />;
}
