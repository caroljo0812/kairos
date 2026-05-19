"""KAIROS — Onchain Memory & Context Engine for Wallets."""
__version__ = "0.1.0"

from kairos.profile import WalletProfile, build_profile
from kairos.biography import generate_biography
from kairos.chains import CHAINS, ChainConfig

__all__ = ["WalletProfile", "build_profile", "generate_biography", "CHAINS", "ChainConfig"]
