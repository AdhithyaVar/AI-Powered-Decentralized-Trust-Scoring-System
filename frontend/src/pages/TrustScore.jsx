import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { trustService } from '../services/trustService'
import { Shield, TrendingUp, AlertTriangle, Award, Lock, Zap } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

export default function TrustScore() {
  const { user } = useAuth()
  const { darkMode } = useTheme()
  const [trustScore, setTrustScore] = useState(null)
  const [history, setHistory] = useState([])
  const [trend, setTrend] = useState(null)
  const [loading, setLoading] = useState(true)
  const [calculating, setCalculating] = useState(false)

  useEffect(() => {
    loadTrustData()
  }, [user])

  const loadTrustData = async () => {
    try {
      // Load latest trust score
      try {
        const score = await trustService.getLatestTrustScore(user.id)
        setTrustScore(score)
      } catch (err) {
        setTrustScore(null)
      }

      // Load history
      try {
        const historyData = await trustService.getTrustScoreHistory(user.id, 10)
        setHistory(historyData)
      } catch (err) {
        setHistory([])
      }

      // Load trend
      try {
        const trendData = await trustService.getTrustTrend(user.id)
        setTrend(trendData)
      } catch (err) {
        setTrend(null)
      }
    } catch (error) {
      console.error('Error loading trust data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleCalculate = async () => {
    setCalculating(true)
    try {
      const newScore = await trustService.calculateTrustScore(user.id)
      setTrustScore(newScore)
      await loadTrustData() // Reload all data
    } catch (error) {
      console.error('Error calculating:', error)
      alert('Failed to calculate trust score')
    } finally {
      setCalculating(false)
    }
  }

  const getScoreColor = (score) => {
    if (score >= 80) return 'text-green-600'
    if (score >= 65) return 'text-blue-600'
    if (score >= 50) return 'text-yellow-600'
    return 'text-red-600'
  }

  const getScoreBg = (score) => {
    if (score >= 80) return 'bg-green-50 dark:bg-green-900/30'
    if (score >= 65) return 'bg-blue-50 dark:bg-blue-900/30'
    if (score >= 50) return 'bg-yellow-50 dark:bg-yellow-900/30'
    return 'bg-red-50 dark:bg-red-900/30'
  }

  // Chart colors for dark mode
  const chartColors = {
    grid: darkMode ? '#374151' : '#e5e7eb',
    text: darkMode ? '#9ca3af' : '#6b7280'
  }

  // Custom tooltip for charts
  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className={`p-3 rounded-lg shadow-lg border ${darkMode ? 'bg-gray-800 border-gray-700 text-gray-100' : 'bg-white border-gray-200 text-gray-900'}`}>
          <p className="font-medium">{label}</p>
          {payload.map((entry, index) => (
            <p key={index} style={{ color: entry.color }}>
              Score: {entry.value.toFixed(1)}
            </p>
          ))}
        </div>
      )
    }
    return null
  }

  // Prepare chart data
  const chartData = history.map((item, index) => ({
    name: `Score ${history.length - index}`,
    score: item.trust_score,
    date: new Date(item.created_at).toLocaleDateString()
  })).reverse()

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-xl text-gray-900 dark:text-gray-100">Loading trust score...</div>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Trust Score</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-2">
          Your AI-powered trust assessment based on blockchain-verified data
        </p>
      </div>

      {trustScore ? (
        <>
          {/* Main Trust Score Card */}
          <div className={`card mb-8 ${getScoreBg(trustScore.trust_score)}`}>
            <div className="grid md:grid-cols-2 gap-8">
              <div className="text-center md:text-left">
                <div className="flex items-center justify-center md:justify-start mb-4">
                  <Shield className={`h-16 w-16 ${getScoreColor(trustScore.trust_score)}`} />
                </div>
                <h2 className="text-4xl font-bold mb-2">
                  <span className={getScoreColor(trustScore.trust_score)}>
                    {trustScore.trust_score.toFixed(1)}
                  </span>
                  <span className="text-2xl text-gray-500"> / 100</span>
                </h2>
                <p className="text-xl font-medium mb-2 text-gray-900 dark:text-white">{trustScore.score_category}</p>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  Confidence: {trustScore.confidence.toFixed(1)}%
                </p>
              </div>

              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="flex items-center text-gray-700 dark:text-gray-300">
                    <Zap className="h-5 w-5 mr-2" />
                    Communication
                  </span>
                  <span className="font-bold text-gray-900 dark:text-white">
                    {trustScore.communication_score > 0 
                      ? trustScore.communication_score.toFixed(1) 
                      : 'No data'}
                  </span>
                </div>

                <div className="flex items-center justify-between">
                  <span className="flex items-center text-gray-700 dark:text-gray-300">
                    <Award className="h-5 w-5 mr-2" />
                    Fraud Risk
                  </span>
                  <span className={`badge ${
                    trustScore.fraud_risk_level === 'Unknown' ? 'badge-info' :
                    trustScore.fraud_risk_score < 25 ? 'badge-success' :
                    trustScore.fraud_risk_score < 50 ? 'badge-warning' :
                    'badge-danger'
                  }`}>
                    {trustScore.fraud_risk_level}
                  </span>
                </div>

                {trustScore.blockchain_verified && (
                  <div className="flex items-center justify-between">
                    <span className="flex items-center text-gray-700 dark:text-gray-300">
                      <Lock className="h-5 w-5 mr-2" />
                      Blockchain
                    </span>
                    <span className="badge badge-success">Verified</span>
                  </div>
                )}

                <div className="flex items-center justify-between">
                  <span className="text-gray-700 dark:text-gray-300">Model Version</span>
                  <span className="font-medium text-gray-900 dark:text-white">{trustScore.model_version}</span>
                </div>
              </div>
            </div>

            <div className="mt-6 pt-6 border-t dark:border-gray-700">
              <button
                onClick={handleCalculate}
                disabled={calculating}
                className="btn btn-primary"
              >
                {calculating ? 'Recalculating...' : 'Recalculate Trust Score'}
              </button>
            </div>
          </div>

          {/* Trend Card */}
          {trend && (
            <div className="card mb-8">
              <h2 className="text-xl font-bold mb-4 flex items-center text-gray-900 dark:text-white">
                <TrendingUp className="h-6 w-6 mr-2 text-primary-600" />
                Trust Score Trend
              </h2>
              <div className="grid md:grid-cols-3 gap-4">
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">Trend</p>
                  <p className={`text-2xl font-bold ${
                    trend.trend === 'improving' ? 'text-green-600' :
                    trend.trend === 'declining' ? 'text-red-600' :
                    'text-gray-600 dark:text-gray-400'
                  }`}>
                    {trend.trend === 'improving' ? '↗ Improving' :
                     trend.trend === 'declining' ? '↘ Declining' :
                     '→ Stable'}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">Current Score</p>
                  <p className="text-2xl font-bold text-gray-900 dark:text-white">{trend.current_score.toFixed(1)}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-600 dark:text-gray-400">Change</p>
                  <p className={`text-2xl font-bold ${trend.change >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                    {trend.change >= 0 ? '+' : ''}{trend.change.toFixed(1)}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* History Chart */}
          {chartData.length > 1 && (
            <div className="card mb-8">
              <h2 className="text-xl font-bold mb-4 text-gray-900 dark:text-white">Score History</h2>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke={chartColors.grid} />
                  <XAxis dataKey="name" tick={{ fill: chartColors.text }} />
                  <YAxis domain={[0, 100]} tick={{ fill: chartColors.text }} />
                  <Tooltip content={<CustomTooltip />} />
                  <Line
                    type="monotone"
                    dataKey="score"
                    stroke="#0ea5e9"
                    strokeWidth={2}
                    dot={{ fill: '#0ea5e9' }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Explanation */}
          {trustScore.explanation && (
            <div className="card">
              <h2 className="text-xl font-bold mb-4 text-gray-900 dark:text-white">Score Explanation (XAI)</h2>
              <div className="bg-blue-50 dark:bg-blue-900/30 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
                <p className="font-medium mb-2 text-gray-900 dark:text-white">Key Factors:</p>
                <ul className="space-y-1 text-sm">
                  {Object.entries(trustScore.explanation.factors || {}).map(([key, value]) => (
                    <li key={key} className="flex items-start text-gray-700 dark:text-gray-300">
                      <span className="text-blue-600 dark:text-blue-400 mr-2">•</span>
                      <span><strong>{key}:</strong> {value}</span>
                    </li>
                  ))}
                </ul>
                {trustScore.explanation.recommendations && (
                  <>
                    <p className="font-medium mt-4 mb-2 text-gray-900 dark:text-white">Recommendations:</p>
                    <ul className="space-y-1 text-sm">
                      {trustScore.explanation.recommendations.map((rec, idx) => (
                        <li key={idx} className="flex items-start text-gray-700 dark:text-gray-300">
                          <span className="text-green-600 dark:text-green-400 mr-2">✓</span>
                          <span>{rec}</span>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </div>
            </div>
          )}
        </>
      ) : (
        <div className="card text-center py-16">
          <AlertTriangle className="h-16 w-16 text-yellow-500 mx-auto mb-4" />
          <h2 className="text-2xl font-bold mb-2 text-gray-900 dark:text-white">No Trust Score Yet</h2>
          <p className="text-gray-600 dark:text-gray-400 mb-6">
            Calculate your first trust score to see your AI-powered assessment
          </p>
          <button
            onClick={handleCalculate}
            disabled={calculating}
            className="btn btn-primary"
          >
            {calculating ? 'Calculating...' : 'Calculate Trust Score'}
          </button>
          <div className="mt-8 max-w-md mx-auto text-left">
            <h3 className="font-bold mb-2 text-gray-900 dark:text-white">Trust Score Features:</h3>
            <ul className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
              <li className="flex items-start">
                <Shield className="h-5 w-5 mr-2 text-primary-600 flex-shrink-0" />
                <span>AI-powered evaluation using 5 trained machine learning models</span>
              </li>
              <li className="flex items-start">
                <Lock className="h-5 w-5 mr-2 text-primary-600 flex-shrink-0" />
                <span>Blockchain-verified immutable score storage</span>
              </li>
              <li className="flex items-start">
                <Zap className="h-5 w-5 mr-2 text-primary-600 flex-shrink-0" />
                <span>Real-time fraud detection and risk assessment</span>
              </li>
              <li className="flex items-start">
                <Award className="h-5 w-5 mr-2 text-primary-600 flex-shrink-0" />
                <span>Explainable AI showing factors affecting your score</span>
              </li>
            </ul>
          </div>
        </div>
      )}
    </div>
  )
}
