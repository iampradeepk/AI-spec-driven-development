import Link from "next/link";

import { buttonClass } from "@/components/ui";

export default function LoginPage() {
  return <main className="mx-auto flex min-h-[75vh] max-w-md items-center px-6"><section className="w-full rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm"><div className="mx-auto grid h-12 w-12 place-items-center rounded-full bg-blue-100 font-bold text-blue-800">D</div><h1 className="mt-5 text-2xl font-bold">Development login</h1><p className="mt-3 text-sm text-slate-600">Local development uses the configured fixed user. Enterprise identity is intentionally deferred.</p><Link className={`${buttonClass} mt-7 w-full`} href="/projects">Continue as developer</Link></section></main>;
}
