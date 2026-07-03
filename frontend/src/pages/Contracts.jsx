import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { contractService } from '../services/contractService'
import { web3Service } from '../services/web3Service'
import { 
  FileText, 
  DollarSign, 
  Clock, 
  CheckCircle, 
  XCircle, 
  AlertTriangle,
  Wallet,
  Plus,
  ChevronDown,
  ChevronUp,
  Loader2,
  Shield,
  Lock,
  Unlock
} from 'lucide-react'

export default function Contracts() {
  const { user } = useAuth()
  const [contracts, setContracts] = useState([])
  const [loading, setLoading] = useState(true)
  const [walletStatus, setWalletStatus] = useState(null)
  const [expandedContract, setExpandedContract] = useState(null)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [actionLoading, setActionLoading] = useState(null)

  useEffect(() => {
    loadContracts()
    checkWalletConnection()
  }, [])

  const loadContracts = async () => {
    try {
      const data = await contractService.getContracts()
      setContracts(data.contracts || data || [])
    } catch (error) {
      console.error('Error loading contracts:', error)
      setContracts([])
    } finally {
      setLoading(false)
    }
  }

  const checkWalletConnection = () => {
    setWalletStatus(web3Service.getStatus())
  }

  const handleConnectWallet = async () => {
    const result = await web3Service.connect()
    setWalletStatus(web3Service.getStatus())
    if (result.success) {
      alert(result.isDemoMode 
        ? 'Connected in Demo Mode! (MetaMask not detected)' 
        : `Connected: ${web3Service.formatAddress()}`)
    }
  }

  const handleDisconnectWallet = () => {
    web3Service.disconnect()
    setWalletStatus(web3Service.getStatus())
  }

  const handleSignContract = async (contractId) => {
    setActionLoading(`sign-${contractId}`)
    try {
      const message = `I agree to contract terms for Contract #${contractId}`
      const signResult = await web3Service.signMessage(message)
      
      if (signResult.success) {
        await contractService.signContract(contractId, signResult.signature)
        await loadContracts()
        alert('Contract signed successfully!')
      }
    } catch (error) {
      console.error('Error signing contract:', error)
      alert('Failed to sign contract')
    } finally {
      setActionLoading(null)
    }
  }

  const handleDepositEscrow = async (contractId, amount) => {
    setActionLoading(`deposit-${contractId}`)
    try {
      const txResult = await web3Service.sendTransaction(
        '0x0000000000000000000000000000000000000000', // Escrow contract address
        amount * 1e18 // Convert to wei
      )
      
      if (txResult.success) {
        await contractService.depositEscrow(contractId, amount)
        await loadContracts()
        alert(`Deposited ${amount} ETH to escrow!`)
      }
    } catch (error) {
      console.error('Error depositing to escrow:', error)
      alert('Failed to deposit to escrow')
    } finally {
      setActionLoading(null)
    }
  }

  const handleApproveMilestone = async (contractId, milestoneId) => {
    setActionLoading(`approve-${milestoneId}`)
    try {
      await contractService.approveMilestone(contractId, milestoneId, 'Good work!', 5)
      await loadContracts()
      alert('Milestone approved! Payment released.')
    } catch (error) {
      console.error('Error approving milestone:', error)
      alert('Failed to approve milestone')
    } finally {
      setActionLoading(null)
    }
  }

  const getStatusBadge = (status) => {
    const styles = {
      active: 'bg-green-100 text-green-800',
      completed: 'bg-blue-100 text-blue-800',
      pending_signature: 'bg-yellow-100 text-yellow-800',
      cancelled: 'bg-red-100 text-red-800',
      disputed: 'bg-orange-100 text-orange-800'
    }
    return styles[status] || 'bg-gray-100 text-gray-800'
  }

  const getMilestoneStatusIcon = (status) => {
    switch (status) {
      case 'completed': return <CheckCircle className="h-5 w-5 text-green-600" />
      case 'in_progress': return <Clock className="h-5 w-5 text-blue-600" />
      case 'rejected': return <XCircle className="h-5 w-5 text-red-600" />
      default: return <Clock className="h-5 w-5 text-gray-400" />
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="h-8 w-8 animate-spin text-primary-600" />
        <span className="ml-2 text-xl text-gray-900 dark:text-gray-100">Loading contracts...</span>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Smart Contracts</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-2">Manage your blockchain-powered contracts and escrow</p>
        </div>
        <div className="flex items-center space-x-4">
          {/* Wallet Connection */}
          <div className="flex items-center space-x-2">
            {walletStatus?.isConnected ? (
              <div className="flex items-center space-x-2">
                <div className={`px-3 py-2 rounded-lg ${walletStatus.isDemoMode ? 'bg-yellow-100' : 'bg-green-100'}`}>
                  <div className="flex items-center space-x-2">
                    <Wallet className={`h-5 w-5 ${walletStatus.isDemoMode ? 'text-yellow-600' : 'text-green-600'}`} />
                    <span className="text-sm font-medium">
                      {web3Service.formatAddress()}
                    </span>
                    {walletStatus.isDemoMode && (
                      <span className="text-xs text-yellow-600">(Demo)</span>
                    )}
                  </div>
                  <div className="text-xs text-gray-500">{walletStatus.networkName}</div>
                </div>
                <button
                  onClick={handleDisconnectWallet}
                  className="btn btn-secondary text-sm"
                >
                  Disconnect
                </button>
              </div>
            ) : (
              <button
                onClick={handleConnectWallet}
                className="btn btn-primary flex items-center space-x-2"
              >
                <Wallet className="h-5 w-5" />
                <span>Connect Wallet</span>
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid md:grid-cols-4 gap-6 mb-8">
        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Active Contracts</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">
                {contracts.filter(c => c.status === 'active').length}
              </p>
            </div>
            <FileText className="h-12 w-12 text-primary-600" />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Total Value</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">
                ${contracts.reduce((sum, c) => sum + (c.total_amount || 0), 0).toLocaleString()}
              </p>
            </div>
            <DollarSign className="h-12 w-12 text-green-600" />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">In Escrow</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">
                ${contracts.reduce((sum, c) => sum + (c.escrow_balance || 0), 0).toLocaleString()}
              </p>
            </div>
            <Lock className="h-12 w-12 text-blue-600" />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Pending Signature</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">
                {contracts.filter(c => c.status === 'pending_signature').length}
              </p>
            </div>
            <AlertTriangle className="h-12 w-12 text-yellow-600" />
          </div>
        </div>
      </div>

      {/* Contracts List */}
      <div className="space-y-4">
        {contracts.length === 0 ? (
          <div className="card text-center py-12">
            <FileText className="h-16 w-16 text-gray-400 dark:text-gray-500 mx-auto mb-4" />
            <h3 className="text-xl font-medium text-gray-900 dark:text-white mb-2">No contracts yet</h3>
            <p className="text-gray-600 dark:text-gray-400 mb-4">Create a contract to start using smart escrow</p>
          </div>
        ) : (
          contracts.map((contract) => (
            <div key={contract.id} className="card">
              {/* Contract Header */}
              <div 
                className="flex items-center justify-between cursor-pointer"
                onClick={() => setExpandedContract(expandedContract === contract.id ? null : contract.id)}
              >
                <div className="flex items-center space-x-4">
                  <div className="bg-primary-100 dark:bg-primary-900/50 rounded-full p-3">
                    <FileText className="h-6 w-6 text-primary-600" />
                  </div>
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                      {contract.project_title}
                    </h3>
                    <p className="text-sm text-gray-600 dark:text-gray-400">
                      {contract.client_name} ↔ {contract.freelancer_name}
                    </p>
                  </div>
                </div>
                <div className="flex items-center space-x-4">
                  <div className="text-right">
                    <p className="text-lg font-bold text-gray-900 dark:text-white">
                      ${contract.total_amount?.toLocaleString()}
                    </p>
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusBadge(contract.status)}`}>
                      {contract.status?.replace('_', ' ')}
                    </span>
                  </div>
                  {expandedContract === contract.id ? 
                    <ChevronUp className="h-6 w-6 text-gray-400" /> : 
                    <ChevronDown className="h-6 w-6 text-gray-400" />
                  }
                </div>
              </div>

              {/* Expanded Contract Details */}
              {expandedContract === contract.id && (
                <div className="mt-6 pt-6 border-t border-gray-200 dark:border-gray-700">
                  {/* Contract Info */}
                  <div className="grid md:grid-cols-3 gap-6 mb-6">
                    <div>
                      <p className="text-sm text-gray-600 dark:text-gray-400">Contract Type</p>
                      <p className="font-medium text-gray-900 dark:text-white capitalize">{contract.contract_type?.replace('_', ' ')}</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-600">Escrow Balance</p>
                      <p className="font-medium text-green-600">${contract.escrow_balance?.toLocaleString()}</p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-600">Signatures</p>
                      <div className="flex items-center space-x-2">
                        <span className={`flex items-center ${contract.signed_by_client ? 'text-green-600' : 'text-gray-400'}`}>
                          {contract.signed_by_client ? <CheckCircle className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
                          <span className="ml-1 text-sm">Client</span>
                        </span>
                        <span className={`flex items-center ${contract.signed_by_freelancer ? 'text-green-600' : 'text-gray-400'}`}>
                          {contract.signed_by_freelancer ? <CheckCircle className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
                          <span className="ml-1 text-sm">Freelancer</span>
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Milestones */}
                  {contract.milestones && contract.milestones.length > 0 && (
                    <div className="mb-6">
                      <h4 className="text-lg font-semibold mb-4">Milestones</h4>
                      <div className="space-y-3">
                        {contract.milestones.map((milestone) => (
                          <div 
                            key={milestone.id} 
                            className="flex items-center justify-between p-4 bg-gray-50 rounded-lg"
                          >
                            <div className="flex items-center space-x-3">
                              {getMilestoneStatusIcon(milestone.status)}
                              <div>
                                <p className="font-medium">{milestone.title}</p>
                                <p className="text-sm text-gray-600">Due: {milestone.due_date}</p>
                              </div>
                            </div>
                            <div className="flex items-center space-x-4">
                              <span className="font-bold">${milestone.amount?.toLocaleString()}</span>
                              {milestone.status === 'in_progress' && user?.user_type === 'client' && (
                                <button
                                  onClick={() => handleApproveMilestone(contract.id, milestone.id)}
                                  disabled={actionLoading === `approve-${milestone.id}`}
                                  className="btn btn-success text-sm"
                                >
                                  {actionLoading === `approve-${milestone.id}` ? (
                                    <Loader2 className="h-4 w-4 animate-spin" />
                                  ) : (
                                    'Approve & Release'
                                  )}
                                </button>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Action Buttons */}
                  <div className="flex space-x-3">
                    {contract.status === 'pending_signature' && !contract.signed_by_client && (
                      <button
                        onClick={() => handleSignContract(contract.id)}
                        disabled={!walletStatus?.isConnected || actionLoading === `sign-${contract.id}`}
                        className="btn btn-primary flex items-center space-x-2"
                      >
                        {actionLoading === `sign-${contract.id}` ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <>
                            <Shield className="h-4 w-4" />
                            <span>Sign Contract</span>
                          </>
                        )}
                      </button>
                    )}
                    
                    {contract.status === 'active' && contract.escrow_balance === 0 && user?.user_type === 'client' && (
                      <button
                        onClick={() => handleDepositEscrow(contract.id, contract.total_amount * 0.5)}
                        disabled={!walletStatus?.isConnected || actionLoading === `deposit-${contract.id}`}
                        className="btn btn-success flex items-center space-x-2"
                      >
                        {actionLoading === `deposit-${contract.id}` ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <>
                            <Lock className="h-4 w-4" />
                            <span>Deposit to Escrow</span>
                          </>
                        )}
                      </button>
                    )}

                    {!walletStatus?.isConnected && (
                      <p className="text-sm text-yellow-600 flex items-center">
                        <AlertTriangle className="h-4 w-4 mr-1" />
                        Connect wallet to perform actions
                      </p>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  )
}
