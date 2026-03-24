import type { Href } from 'expo-router';
import { Redirect } from 'expo-router';

export default function Index() {
  return (
    <Redirect
      href={
        `/analyses/cccccccc-0000-0000-0000-000000000555/dddddddd-0000-0000-0000-000000000444` as Href
      }
    />
  );
}
