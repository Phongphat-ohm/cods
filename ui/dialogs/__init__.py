"""
Dialogs Package
Modular dialogs and modals for CODS.
"""
from ui.dialogs.base_dialog import BaseModalDialog, confirm_destructive, confirm_action
from ui.dialogs.template_select_dialog import TemplateSelectDialog
from ui.dialogs.template_manager_dialog import TemplateManagerDialog
from ui.dialogs.save_template_modal import SaveTemplateModal
from ui.dialogs.bench_manager_dialog import BenchManagerDialog
from ui.dialogs.signatory_role_manager_dialog import SignatoryRoleManagerDialog
from ui.dialogs.court_settings_dialog import CourtSettingsDialog
from ui.dialogs.shortcuts_guide_dialog import ShortcutsGuideDialog
from ui.dialogs.welcome_wizard_dialog import WelcomeWizardDialog
from ui.dialogs.variable_define_dialog import VariableDefineDialog
from ui.dialogs.about_dialog import AboutDialog
from ui.dialogs.template_recovery_dialog import TemplateRecoveryDialog
from ui.dialogs.doc_summary_dialog import DocumentSummaryDialog
from ui.dialogs.template_share_dialog import TemplateShareDialog

__all__ = [
    "BaseModalDialog",
    "confirm_destructive",
    "confirm_action",
    "TemplateSelectDialog",
    "TemplateManagerDialog",
    "SaveTemplateModal",
    "BenchManagerDialog",
    "SignatoryRoleManagerDialog",
    "CourtSettingsDialog",
    "ShortcutsGuideDialog",
    "WelcomeWizardDialog",
    "VariableDefineDialog",
    "AboutDialog",
    "TemplateRecoveryDialog",
    "DocumentSummaryDialog",
    "TemplateShareDialog",
]
