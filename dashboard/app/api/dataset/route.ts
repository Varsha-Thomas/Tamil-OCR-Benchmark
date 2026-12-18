import { NextResponse } from "next/server";
import manifest from "@/data/eval-manifest.json";

export async function GET() {
  return NextResponse.json({ items: manifest });
}
