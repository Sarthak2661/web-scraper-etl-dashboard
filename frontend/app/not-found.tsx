import Link from "next/link";
import { SearchX } from "lucide-react";

export default function NotFound() {
  return <main className="standalone-state"><SearchX size={28} /><h1>Page not found</h1><p>The page may have moved as the SkillSync workspace was simplified.</p><Link className="button primary" href="/dashboard">Return to overview</Link></main>;
}
