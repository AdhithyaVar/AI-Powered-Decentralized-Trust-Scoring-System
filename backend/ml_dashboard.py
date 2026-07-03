"""
ML System Visual Dashboard
Shows current status of all ML components with color-coded indicators
"""

import sys
import warnings
from pathlib import Path
import json
from datetime import datetime

warnings.filterwarnings('ignore')

# Color codes for terminal
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    MAGENTA = '\033[95m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'

def colored(text, color):
    """Return colored text"""
    return f"{color}{text}{Colors.END}"

def print_banner():
    """Print dashboard banner"""
    print("\n" + Colors.BOLD + Colors.CYAN + "="*70)
    print(" "*20 + "ML SYSTEM DASHBOARD")
    print("="*70 + Colors.END + "\n")

def get_status_icon(status, metric=None):
    """Get status icon and color"""
    if status == "excellent":
        return colored("●", Colors.GREEN), colored("EXCELLENT", Colors.GREEN)
    elif status == "good":
        return colored("●", Colors.YELLOW), colored("GOOD", Colors.YELLOW)
    elif status == "warning":
        return colored("●", Colors.YELLOW), colored("WARNING", Colors.YELLOW)
    elif status == "error":
        return colored("●", Colors.RED), colored("ERROR", Colors.RED)
    else:
        return colored("○", Colors.WHITE), colored("UNKNOWN", Colors.WHITE)

def check_packages():
    """Check package versions"""
    packages = {
        'numpy': 'numpy',
        'scikit-learn': 'sklearn',
        'pandas': 'pandas',
        'nltk': 'nltk',
    }
    
    results = {}
    all_installed = True
    
    for name, import_name in packages.items():
        try:
            module = __import__(import_name)
            version = getattr(module, '__version__', 'unknown')
            results[name] = {'installed': True, 'version': version}
        except ImportError:
            results[name] = {'installed': False}
            all_installed = False
    
    return results, all_installed

def check_models():
    """Check model files"""
    import pickle
    
    models_path = Path("./trained_models")
    
    if not models_path.exists():
        return {'status': 'error', 'message': 'Directory not found'}, 0
    
    model_files = {
        'trust_scoring_ensemble.pkl': 'Trust Scoring',
        'fraud_detection_models.pkl': 'Fraud Detection',
        'data_pipeline.pkl': 'Data Pipeline',
        'nlp_model.pkl': 'NLP Model',
        'model_metadata.json': 'Metadata',
        'model_report.json': 'Report',
        'feature_importance.json': 'Feature Importance'
    }
    
    results = {}
    total_warnings = 0
    
    for filename, display_name in model_files.items():
        file_path = models_path / filename
        
        if not file_path.exists():
            results[display_name] = {'status': 'error', 'message': 'Missing'}
            continue
        
        if filename.endswith('.json'):
            results[display_name] = {'status': 'good', 'size': file_path.stat().st_size / 1024}
            continue
        
        # Try loading pickle files
        try:
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always")
                with open(file_path, 'rb') as f:
                    pickle.load(f)
                
                warning_count = len(w)
                total_warnings += warning_count
                
                if warning_count == 0:
                    results[display_name] = {'status': 'excellent', 'warnings': 0}
                else:
                    results[display_name] = {'status': 'warning', 'warnings': warning_count}
        except Exception as e:
            results[display_name] = {'status': 'error', 'message': str(e)[:30]}
    
    return results, total_warnings

def check_components():
    """Check ML components"""
    sys.path.insert(0, str(Path.cwd() / "app"))
    
    components = {
        'Data Generator': ('ml.data_generator', 'TrustDataGenerator'),
        'Fraud Detector': ('ml.fraud_detector', 'FraudDetector'),
        'NLP Analyzer': ('ml.nlp_analyzer', 'NLPAnalyzer'),
    }
    
    results = {}
    
    for name, (module_name, class_name) in components.items():
        try:
            module = __import__(module_name, fromlist=[class_name])
            cls = getattr(module, class_name)
            instance = cls()
            results[name] = {'status': 'excellent'}
        except Exception as e:
            results[name] = {'status': 'error', 'message': str(e)[:30]}
    
    return results

def load_metadata():
    """Load model metadata"""
    metadata_path = Path("./trained_models/model_metadata.json")
    
    if not metadata_path.exists():
        return None
    
    try:
        with open(metadata_path, 'r') as f:
            return json.load(f)
    except:
        return None

def print_section_header(title):
    """Print section header"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'─'*70}")
    print(f"  {title}")
    print(f"{'─'*70}{Colors.END}\n")

def print_package_status(packages, all_installed):
    """Print package status"""
    print_section_header("📦 PACKAGE VERSIONS")
    
    for name, info in packages.items():
        if info['installed']:
            icon, status = get_status_icon("excellent")
            version = colored(f"v{info['version']}", Colors.WHITE)
            print(f"  {icon} {name:20s} {version}")
        else:
            icon, status = get_status_icon("error")
            print(f"  {icon} {name:20s} {colored('NOT INSTALLED', Colors.RED)}")
    
    if all_installed:
        print(f"\n  {colored('✓', Colors.GREEN)} All packages installed\n")
    else:
        print(f"\n  {colored('⚠', Colors.YELLOW)} Some packages missing\n")

def print_model_status(models, total_warnings):
    """Print model status"""
    print_section_header("🤖 MODEL FILES")
    
    for name, info in models.items():
        status = info['status']
        icon, status_text = get_status_icon(status)
        
        if 'warnings' in info:
            details = f"{info['warnings']} warnings"
            if info['warnings'] > 0:
                details = colored(details, Colors.YELLOW)
        elif 'size' in info:
            details = f"{info['size']:.1f} KB"
        elif 'message' in info:
            details = colored(info['message'], Colors.RED)
        else:
            details = "OK"
        
        print(f"  {icon} {name:25s} {details}")
    
    if total_warnings == 0:
        print(f"\n  {colored('✓', Colors.GREEN)} No version warnings\n")
    else:
        print(f"\n  {colored('⚠', Colors.YELLOW)} {total_warnings} version warnings detected")
        print(f"  {colored('→', Colors.CYAN)} Run: python fix_ml_warnings.py\n")

def print_component_status(components):
    """Print component status"""
    print_section_header("⚙️  ML COMPONENTS")
    
    all_good = True
    for name, info in components.items():
        status = info['status']
        icon, status_text = get_status_icon(status)
        
        if 'message' in info:
            details = colored(info['message'], Colors.RED)
            all_good = False
        else:
            details = "Loaded successfully"
        
        print(f"  {icon} {name:25s} {details}")
    
    if all_good:
        print(f"\n  {colored('✓', Colors.GREEN)} All components working\n")
    else:
        print(f"\n  {colored('⚠', Colors.YELLOW)} Some components need attention\n")

def print_metadata_info(metadata):
    """Print metadata information"""
    if not metadata:
        return
    
    print_section_header("📊 MODEL INFORMATION")
    
    if 'training_date' in metadata:
        date = datetime.fromisoformat(metadata['training_date']).strftime("%Y-%m-%d %H:%M")
        print(f"  Last Trained: {colored(date, Colors.CYAN)}")
    
    if 'version' in metadata:
        print(f"  Version:      {colored(metadata['version'], Colors.CYAN)}")
    
    if 'status' in metadata:
        status_color = Colors.GREEN if metadata['status'] == 'production_ready' else Colors.YELLOW
        print(f"  Status:       {colored(metadata['status'], status_color)}")
    
    if 'versions' in metadata:
        print(f"\n  Package Versions:")
        for pkg, ver in metadata['versions'].items():
            print(f"    {pkg:15s} {colored(ver, Colors.WHITE)}")
    
    if 'models' in metadata:
        print(f"\n  Model Details:")
        for model_name, model_info in metadata['models'].items():
            if isinstance(model_info, dict) and 'status' in model_info:
                status = colored(model_info['status'], Colors.CYAN)
                print(f"    {model_name:15s} {status}")
    
    print()

def calculate_overall_health(packages_ok, total_warnings, components):
    """Calculate overall health score"""
    score = 0
    max_score = 100
    
    # Packages (30 points)
    if packages_ok:
        score += 30
    
    # Warnings (40 points)
    if total_warnings == 0:
        score += 40
    elif total_warnings <= 3:
        score += 20
    
    # Components (30 points)
    working_components = sum(1 for c in components.values() if c['status'] == 'excellent')
    total_components = len(components)
    score += (working_components / total_components) * 30
    
    return int(score)

def print_overall_status(health_score, total_warnings):
    """Print overall system status"""
    print_section_header("🎯 OVERALL SYSTEM STATUS")
    
    # Health bar
    bar_length = 50
    filled = int((health_score / 100) * bar_length)
    empty = bar_length - filled
    
    if health_score >= 90:
        bar_color = Colors.GREEN
        status = "EXCELLENT"
        icon = "🟢"
    elif health_score >= 70:
        bar_color = Colors.YELLOW
        status = "GOOD"
        icon = "🟡"
    else:
        bar_color = Colors.RED
        status = "NEEDS ATTENTION"
        icon = "🔴"
    
    bar = colored("█" * filled, bar_color) + "░" * empty
    
    print(f"  Health Score: {bar} {colored(f'{health_score}%', bar_color)}")
    print(f"  Status:       {icon} {colored(status, bar_color)}")
    print(f"  Warnings:     {total_warnings}")
    
    print()

def print_recommendations(health_score, total_warnings, packages_ok, components):
    """Print recommendations"""
    if health_score == 100 and total_warnings == 0:
        print_section_header("✅ SYSTEM STATUS: PERFECT")
        print(f"  {colored('All systems operational!', Colors.GREEN)}")
        print(f"  {colored('ML system is ready for production.', Colors.GREEN)}\n")
        return
    
    print_section_header("📝 RECOMMENDED ACTIONS")
    
    actions = []
    
    if not packages_ok:
        actions.append("Install missing packages: pip install -r requirements.txt")
    
    if total_warnings > 0:
        actions.append(f"Fix {total_warnings} version warnings: python fix_ml_warnings.py")
    
    failed_components = [name for name, info in components.items() if info['status'] != 'excellent']
    if failed_components:
        actions.append(f"Check failed components: {', '.join(failed_components)}")
    
    if not actions:
        actions.append("Run full test suite: pytest tests/test_ml.py -v")
    
    for i, action in enumerate(actions, 1):
        print(f"  {colored(f'{i}.', Colors.CYAN)} {action}")
    
    print()

def print_quick_commands():
    """Print quick command reference"""
    print_section_header("🚀 QUICK COMMANDS")
    
    commands = [
        ("Test system", "python test_ml_quick.py"),
        ("Fix warnings", "python fix_ml_warnings.py"),
        ("Diagnose issues", "python diagnose_ml_warnings.py"),
        ("Run tests", "pytest tests/test_ml.py -v"),
    ]
    
    for desc, cmd in commands:
        print(f"  {colored('→', Colors.CYAN)} {desc:20s} {colored(cmd, Colors.WHITE)}")
    
    print()

def main():
    """Main dashboard"""
    print_banner()
    
    # Check all systems
    packages, packages_ok = check_packages()
    models, total_warnings = check_models()
    components = check_components()
    metadata = load_metadata()
    
    # Print sections
    print_package_status(packages, packages_ok)
    print_model_status(models, total_warnings)
    print_component_status(components)
    print_metadata_info(metadata)
    
    # Calculate and print overall status
    health_score = calculate_overall_health(packages_ok, total_warnings, components)
    print_overall_status(health_score, total_warnings)
    
    # Print recommendations
    print_recommendations(health_score, total_warnings, packages_ok, components)
    
    # Print quick commands
    print_quick_commands()
    
    # Footer
    print(Colors.BOLD + Colors.CYAN + "="*70)
    print(" "*15 + "Dashboard generated at " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("="*70 + Colors.END + "\n")

if __name__ == "__main__":
    main()
