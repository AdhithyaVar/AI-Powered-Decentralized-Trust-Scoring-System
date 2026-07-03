import { Link } from 'react-router-dom'
import { Shield, Users, TrendingUp, Lock, Zap, Award } from 'lucide-react'

export default function Home() {
  return (
    <div className="max-w-6xl mx-auto">
      {/* Hero Section */}
      <div className="text-center py-20">
        <div className="flex justify-center mb-6">
          <Shield className="h-24 w-24 text-primary-600" />
        </div>
        <h1 className="text-6xl font-bold text-gray-900 dark:text-white mb-6">
          AI-Powered Trust Scoring System
        </h1>
        <p className="text-2xl text-gray-600 dark:text-gray-400 mb-8 max-w-3xl mx-auto">
          Blockchain-based decentralized trust evaluation for freelancers and clients
          using machine learning and privacy-preserving technology
        </p>
        <div className="flex justify-center space-x-4">
          <Link to="/register" className="btn btn-primary text-lg px-8 py-3">
            Get Started Free
          </Link>
          <Link to="/login" className="btn btn-secondary text-lg px-8 py-3">
            Login
          </Link>
        </div>
      </div>

      {/* Features Section */}
      <div className="grid md:grid-cols-3 gap-8 py-16">
        <div className="card text-center">
          <div className="flex justify-center mb-4">
            <Zap className="h-12 w-12 text-primary-600" />
          </div>
          <h3 className="text-xl font-bold mb-2 text-gray-900 dark:text-white">AI-Powered Scoring</h3>
          <p className="text-gray-600 dark:text-gray-400">
            Machine learning models evaluate trust based on project history, 
            communication quality, and behavioral patterns
          </p>
        </div>

        <div className="card text-center">
          <div className="flex justify-center mb-4">
            <Lock className="h-12 w-12 text-primary-600" />
          </div>
          <h3 className="text-xl font-bold mb-2 text-gray-900 dark:text-white">Blockchain Security</h3>
          <p className="text-gray-600 dark:text-gray-400">
            Immutable trust scores stored on blockchain with smart contracts 
            ensuring transparency and tamper-proof records
          </p>
        </div>

        <div className="card text-center">
          <div className="flex justify-center mb-4">
            <Award className="h-12 w-12 text-primary-600" />
          </div>
          <h3 className="text-xl font-bold mb-2 text-gray-900 dark:text-white">Privacy Preserving</h3>
          <p className="text-gray-600 dark:text-gray-400">
            Federated learning and zero-knowledge proofs protect your data 
            while maintaining accurate trust assessments
          </p>
        </div>
      </div>

      {/* How It Works Section */}
      <div className="py-16">
        <h2 className="text-4xl font-bold text-center mb-12 text-gray-900 dark:text-white">How It Works</h2>
        <div className="grid md:grid-cols-4 gap-6">
          <div className="text-center">
            <div className="bg-primary-100 dark:bg-primary-900/50 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
              <span className="text-2xl font-bold text-primary-600 dark:text-primary-400">1</span>
            </div>
            <h3 className="font-bold mb-2 text-gray-900 dark:text-white">Register</h3>
            <p className="text-gray-600 dark:text-gray-400">Create your account as freelancer or client</p>
          </div>
          <div className="text-center">
            <div className="bg-primary-100 dark:bg-primary-900/50 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
              <span className="text-2xl font-bold text-primary-600 dark:text-primary-400">2</span>
            </div>
            <h3 className="font-bold mb-2 text-gray-900 dark:text-white">Complete Projects</h3>
            <p className="text-gray-600 dark:text-gray-400">Work on projects and build your history</p>
          </div>
          <div className="text-center">
            <div className="bg-primary-100 dark:bg-primary-900/50 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
              <span className="text-2xl font-bold text-primary-600 dark:text-primary-400">3</span>
            </div>
            <h3 className="font-bold mb-2 text-gray-900 dark:text-white">Get Scored</h3>
            <p className="text-gray-600 dark:text-gray-400">AI evaluates your trustworthiness</p>
          </div>
          <div className="text-center">
            <div className="bg-primary-100 dark:bg-primary-900/50 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
              <span className="text-2xl font-bold text-primary-600 dark:text-primary-400">4</span>
            </div>
            <h3 className="font-bold mb-2 text-gray-900 dark:text-white">Build Trust</h3>
            <p className="text-gray-600 dark:text-gray-400">Gain reputation and more opportunities</p>
          </div>
        </div>
      </div>

      {/* CTA Section */}
      <div className="text-center py-16 bg-gray-100 dark:bg-gray-800 rounded-lg">
        <h2 className="text-3xl font-bold mb-4 text-gray-900 dark:text-white">Ready to Build Your Trust Score?</h2>
        <p className="text-xl text-gray-600 dark:text-gray-400 mb-8">
          Join thousands of freelancers and clients using our platform
        </p>
        <Link to="/register" className="btn btn-primary text-lg px-8 py-3">
          Start Now - It's Free
        </Link>
      </div>
    </div>
  )
}
