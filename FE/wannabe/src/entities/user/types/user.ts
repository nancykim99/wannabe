export type UserMeDto = {
  id: string;
  email: string;
  nickname: string | null;
  profileImageUrl: string | null;
  provider: string;
  role: string;
  createdAt: string;
};
