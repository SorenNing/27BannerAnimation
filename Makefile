TARGET := iphone:clang:latest:16.0
ARCHS ?= arm64e
THEOS_PACKAGE_SCHEME ?= roothide
INSTALL_TARGET_PROCESSES = SpringBoard

include $(THEOS)/makefiles/common.mk

TWEAK_NAME = BannerAnimation27

BannerAnimation27_FILES = src/NB27Banner.m src/NB27Compact.m
BannerAnimation27_CFLAGS = -Os -fobjc-arc -Wall -Wextra -Wno-deprecated-declarations -fno-ptrauth-objc-class-ro -Isrc
BannerAnimation27_LDFLAGS = -Wl,-dead_strip
BannerAnimation27_FRAMEWORKS = UIKit Foundation CoreFoundation QuartzCore CoreGraphics

include $(THEOS_MAKE_PATH)/tweak.mk

SUBPROJECTS += prefs
include $(THEOS_MAKE_PATH)/aggregate.mk
