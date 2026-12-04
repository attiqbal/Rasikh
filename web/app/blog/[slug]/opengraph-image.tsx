import { ImageResponse } from "next/og";
import { EXAM_LABEL } from "@/lib/blog";
import { POSTS, getPost } from "@/lib/blog-data";

// Share card for one post: the post's title on the same dark poster as the site card.
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";
export const dynamicParams = false;
export const generateStaticParams = () => POSTS.map((p) => ({ slug: p.slug }));

export default async function PostImage({ params }: { params: Promise<{ slug: string }> }) {
  const post = getPost((await params).slug);
  const title = post?.title ?? "Study guides";
  const tag = post ? EXAM_LABEL[post.exam] : "Examutor";
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", background: "#141414", color: "#fdf9f0", padding: 72 }}>
        <div style={{ display: "flex", fontSize: 34, fontWeight: 800, letterSpacing: -1 }}>EXAMUTOR · <span style={{ color: "#C7FF69", marginLeft: 12 }}>{tag.toUpperCase()}</span></div>
        <div style={{ display: "flex", fontSize: title.length > 60 ? 62 : 74, lineHeight: 1.05, letterSpacing: -2 }}>{title}</div>
        <div style={{ display: "flex", fontSize: 26, color: "#A3A3A3" }}>Study guides · examutor.com</div>
      </div>
    ),
    size,
  );
}
