import unittest
from unittest.mock import patch
from PySide6 import QtCore,QtWidgets as Q
from signalstudio.appearance import install_appearance,AppearanceSettings


class AppearanceUpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=Q.QApplication.instance() or Q.QApplication([])

    def setUp(self):
        self.manager=install_appearance();self.saved=self.manager.values
        self.manager.set_values(AppearanceSettings(),persist=False)
        self.window=Q.QWidget();self.layout=Q.QVBoxLayout(self.window)
        self.button=Q.QPushButton('Existing control');self.layout.addWidget(self.button)
        self.window.show()
        for _ in range(4):self.app.processEvents()
        self.manager.apply_all()

    def tearDown(self):
        self.window.close();self.window.deleteLater();self.app.processEvents()
        self.manager.set_values(self.saved,persist=False)

    def test_showing_styled_controls_does_not_rescan_the_workspace(self):
        with patch.object(self.manager,'apply_all',wraps=self.manager.apply_all) as apply:
            self.button.hide();self.button.show()
            for _ in range(3):self.app.processEvents()
        apply.assert_not_called()

    def test_new_controls_are_styled_and_theme_changes_still_apply(self):
        child=Q.QLabel('New label');child.setStyleSheet('color:#dce7f5; font-size:12px;')
        self.layout.addWidget(child);child.show()
        for _ in range(3):self.app.processEvents()
        self.assertEqual(child._studio_appearance_generation,self.manager.generation)
        self.manager.set_values(AppearanceSettings(theme='white',font_px=16),persist=False)
        self.assertIn('16px',child.styleSheet())
        self.assertNotIn('#dce7f5',child.styleSheet())
        self.manager.set_values(AppearanceSettings(),persist=False)
        self.assertIn('12px',child.styleSheet());self.assertIn('#dce7f5',child.styleSheet())

    def test_pending_deleted_popup_is_ignored(self):
        popup=Q.QWidget(None,QtCore.Qt.Popup);popup.show();popup.deleteLater()
        Q.QApplication.sendPostedEvents(None,QtCore.QEvent.DeferredDelete)
        self.manager.apply_all()


if __name__=='__main__':unittest.main()
