TARGET := iphone:clang:latest:16.0
ARCHS ?= arm64e

include $(THEOS)/makefiles/common.mk

BUNDLE_NAME = BannerAnimation27Prefs

BannerAnimation27Prefs_FILES = NB27SARootListController.m
BannerAnimation27Prefs_INSTALL_PATH = /Library/PreferenceBundles
BannerAnimation27Prefs_FRAMEWORKS = UIKit Foundation CoreFoundation CoreGraphics
BannerAnimation27Prefs_PRIVATE_FRAMEWORKS = Preferences
BannerAnimation27Prefs_LDFLAGS += -Flinker -Wl,-dead_strip
BannerAnimation27Prefs_CFLAGS = -Os -fobjc-arc -Wall -Wextra -Wno-deprecated-declarations -fno-ptrauth-objc-class-ro

include $(THEOS_MAKE_PATH)/bundle.mk
