import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Examutor SAT",
    short_name: "Examutor",
    description: "Digital SAT practice that adapts to you.",
    start_url: "/",
    display: "standalone",
    background_color: "#1f1d01",
    theme_color: "#1f1d01",
  };
}
