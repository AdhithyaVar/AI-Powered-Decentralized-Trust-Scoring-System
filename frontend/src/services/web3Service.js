/**
 * Web3 Wallet Service
 * Handles wallet connection and blockchain interactions
 * Works with MetaMask or provides demo mode for testing
 */

class Web3Service {
  constructor() {
    this.isConnected = false
    this.account = null
    this.chainId = null
    this.isDemoMode = true // Default to demo mode if MetaMask not available
  }

  // Check if MetaMask is available
  isMetaMaskAvailable() {
    return typeof window !== 'undefined' && typeof window.ethereum !== 'undefined'
  }

  // Connect wallet
  async connect() {
    if (!this.isMetaMaskAvailable()) {
      // Demo mode - simulate wallet connection
      this.isDemoMode = true
      this.account = '0x' + Array(40).fill(0).map(() => 
        Math.floor(Math.random() * 16).toString(16)
      ).join('')
      this.chainId = '0x539' // Ganache default
      this.isConnected = true
      
      return {
        success: true,
        account: this.account,
        chainId: this.chainId,
        isDemoMode: true,
        message: 'Connected in demo mode (MetaMask not detected)'
      }
    }

    try {
      // Request account access
      const accounts = await window.ethereum.request({
        method: 'eth_requestAccounts'
      })

      if (accounts.length === 0) {
        throw new Error('No accounts found')
      }

      this.account = accounts[0]
      this.chainId = await window.ethereum.request({ method: 'eth_chainId' })
      this.isConnected = true
      this.isDemoMode = false

      // Listen for account changes
      window.ethereum.on('accountsChanged', (accounts) => {
        if (accounts.length === 0) {
          this.disconnect()
        } else {
          this.account = accounts[0]
        }
      })

      // Listen for chain changes
      window.ethereum.on('chainChanged', (chainId) => {
        this.chainId = chainId
        window.location.reload()
      })

      return {
        success: true,
        account: this.account,
        chainId: this.chainId,
        isDemoMode: false
      }
    } catch (error) {
      console.error('Failed to connect wallet:', error)
      return {
        success: false,
        error: error.message
      }
    }
  }

  // Disconnect wallet
  disconnect() {
    this.isConnected = false
    this.account = null
    this.chainId = null
    this.isDemoMode = true
  }

  // Get current connection status
  getStatus() {
    return {
      isConnected: this.isConnected,
      account: this.account,
      chainId: this.chainId,
      isDemoMode: this.isDemoMode,
      networkName: this.getNetworkName()
    }
  }

  // Get network name from chain ID
  getNetworkName() {
    const networks = {
      '0x1': 'Ethereum Mainnet',
      '0x5': 'Goerli Testnet',
      '0xaa36a7': 'Sepolia Testnet',
      '0x539': 'Ganache Local',
      '0x7a69': 'Hardhat Local'
    }
    return networks[this.chainId] || `Chain ${this.chainId}`
  }

  // Format address for display
  formatAddress(address = this.account) {
    if (!address) return ''
    return `${address.slice(0, 6)}...${address.slice(-4)}`
  }

  // Get account balance (demo mode returns fake balance)
  async getBalance() {
    if (this.isDemoMode) {
      return {
        wei: '5000000000000000000',
        eth: '5.0'
      }
    }

    if (!this.isConnected || !this.account) {
      return { wei: '0', eth: '0' }
    }

    try {
      const balance = await window.ethereum.request({
        method: 'eth_getBalance',
        params: [this.account, 'latest']
      })
      
      const wei = parseInt(balance, 16).toString()
      const eth = (parseInt(balance, 16) / 1e18).toFixed(4)
      
      return { wei, eth }
    } catch (error) {
      console.error('Failed to get balance:', error)
      return { wei: '0', eth: '0' }
    }
  }

  // Sign message (for contract signing)
  async signMessage(message) {
    if (this.isDemoMode) {
      // Simulate signature in demo mode
      return {
        success: true,
        signature: '0x' + Array(130).fill(0).map(() => 
          Math.floor(Math.random() * 16).toString(16)
        ).join(''),
        isDemoMode: true
      }
    }

    try {
      const signature = await window.ethereum.request({
        method: 'personal_sign',
        params: [message, this.account]
      })

      return {
        success: true,
        signature
      }
    } catch (error) {
      console.error('Failed to sign message:', error)
      return {
        success: false,
        error: error.message
      }
    }
  }

  // Send transaction (for escrow deposits, etc.)
  async sendTransaction(to, value, data = '0x') {
    if (this.isDemoMode) {
      // Simulate transaction in demo mode
      return {
        success: true,
        hash: '0x' + Array(64).fill(0).map(() => 
          Math.floor(Math.random() * 16).toString(16)
        ).join(''),
        isDemoMode: true
      }
    }

    try {
      const txHash = await window.ethereum.request({
        method: 'eth_sendTransaction',
        params: [{
          from: this.account,
          to,
          value: '0x' + parseInt(value).toString(16),
          data
        }]
      })

      return {
        success: true,
        hash: txHash
      }
    } catch (error) {
      console.error('Transaction failed:', error)
      return {
        success: false,
        error: error.message
      }
    }
  }
}

// Singleton instance
export const web3Service = new Web3Service()
