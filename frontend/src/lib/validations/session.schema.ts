import { z } from "zod";

export const sessionFormSchema = z.object({
  name: z.string().min(1, "Session name is required").max(100),
  description: z.string(),
});

export type SessionFormData = z.infer<typeof sessionFormSchema>;
