import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Examutor",
    short_name: "Examutor",
    description: "Online testing and tuition: practice tests, mock exams, lessons and a tutor.",
    start_url: "/",
    display: "standalone",
    background_color: "#141414",
    theme_color: "#141414",
  };
}
