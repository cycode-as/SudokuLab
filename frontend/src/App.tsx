import { BrowserRouter, Routes, Route } from 'react-router-dom'
import NavBar from './components/NavBar'
import Dashboard from './pages/Dashboard'
import SudokuSolver from './pages/SudokuSolver'
import SudokuPlay from './pages/SudokuPlay'
import PerformanceAnalysis from './pages/PerformanceAnalysis'
import ResultsReports from './pages/ResultsReports'

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-canvas">
        <NavBar />
        <main className="max-w-5xl mx-auto px-4 py-8">
          <Routes>
            <Route path="/"         element={<Dashboard />} />
            <Route path="/play"     element={<SudokuPlay />} />
            <Route path="/solver"   element={<SudokuSolver />} />
            <Route path="/analysis" element={<PerformanceAnalysis />} />
            <Route path="/reports"  element={<ResultsReports />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
