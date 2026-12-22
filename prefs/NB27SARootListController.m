#import <UIKit/UIKit.h>
#import <CoreFoundation/CoreFoundation.h>

@interface PSSpecifier : NSObject
@property (nonatomic, strong) NSString *name;
- (id)propertyForKey:(NSString *)key;
- (void)setProperty:(id)value forKey:(NSString *)key;
@end

@interface PSListController : UIViewController {
@protected
    NSArray *_specifiers;
}
@property (nonatomic, readonly) UITableView *table;
- (NSArray *)loadSpecifiersFromPlistName:(NSString *)name target:(id)target;
- (void)reloadSpecifiers;
- (id)readPreferenceValue:(PSSpecifier *)specifier;
- (void)setPreferenceValue:(id)value specifier:(PSSpecifier *)specifier;
@end

static NSString *const kNB27SADomain = @"com.ning.27banneranimation";
static NSString *const kNB27SAChanged = @"com.ning.27banneranimation/changed";

@interface NB27SARootListController : PSListController
@end

@implementation NB27SARootListController

- (NSArray *)specifiers {
    if (!_specifiers) {
        _specifiers = [self loadSpecifiersFromPlistName:@"Root" target:self];
    }
    return _specifiers;
}

- (void)viewDidLoad {
    [super viewDidLoad];
    self.title = @"通知横幅动画";
    UIView *header = [[UIView alloc] initWithFrame:CGRectMake(0, 0, 0, 72)];
    UILabel *title = [UILabel new];
    title.text = @"通知横幅动画";
    title.font = [UIFont systemFontOfSize:28 weight:UIFontWeightBold];
    title.translatesAutoresizingMaskIntoConstraints = NO;
    [header addSubview:title];
    [title.centerXAnchor constraintEqualToAnchor:header.centerXAnchor].active = YES;
    [title.centerYAnchor constraintEqualToAnchor:header.centerYAnchor].active = YES;
    self.table.tableHeaderView = header;
}

- (id)readPreferenceValue:(PSSpecifier *)specifier {
    NSString *key = [specifier propertyForKey:@"key"];
    if (!key.length) return [specifier propertyForKey:@"default"];
    CFPreferencesAppSynchronize((__bridge CFStringRef)kNB27SADomain);
    id val = CFBridgingRelease(CFPreferencesCopyAppValue((__bridge CFStringRef)key, (__bridge CFStringRef)kNB27SADomain));
    return val ?: [specifier propertyForKey:@"default"];
}

- (void)setPreferenceValue:(id)value specifier:(PSSpecifier *)specifier {
    NSString *key = [specifier propertyForKey:@"key"];
    if (!key.length) return;
    CFPreferencesSetAppValue((__bridge CFStringRef)key, (__bridge CFPropertyListRef)value, (__bridge CFStringRef)kNB27SADomain);
    CFPreferencesAppSynchronize((__bridge CFStringRef)kNB27SADomain);
    CFNotificationCenterPostNotification(
        CFNotificationCenterGetDarwinNotifyCenter(),
        (__bridge CFStringRef)kNB27SAChanged,
        NULL, NULL, YES);
}

- (void)resetSettings {
    NSArray<NSString *> *keys = @[
        @"BannerAnimationEnabled",
        @"BannerOriginMode",
        @"BannerElasticity",
        @"BannerTransitionScale",
        @"BannerDwellScale"
    ];
    for (NSString *key in keys) {
        CFPreferencesSetAppValue((__bridge CFStringRef)key, NULL, (__bridge CFStringRef)kNB27SADomain);
    }
    CFPreferencesAppSynchronize((__bridge CFStringRef)kNB27SADomain);
    CFNotificationCenterPostNotification(
        CFNotificationCenterGetDarwinNotifyCenter(),
        (__bridge CFStringRef)kNB27SAChanged,
        NULL, NULL, YES);
    [self reloadSpecifiers];
}

@end
