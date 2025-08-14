
import Topbar from './Topbar'

export default function Page({ title, children }:{ title: string, children: React.ReactNode }){
  return (
    <div className="min-h-screen bg-gray-50">
      <Topbar />
      <div className="max-w-7xl mx-auto p-4">
        <h1 className="text-xl font-semibold mb-4">{title}</h1>
        <div className="bg-white rounded-lg shadow p-4">{children}</div>
      </div>
    </div>
  )
}
