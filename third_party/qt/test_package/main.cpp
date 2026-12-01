#include <QApplication>
#include <QAudioFormat>
#include <QByteArray>
#include <QColor>
#include <QDebug>
#include <QFile>
#include <QHostAddress>
#include <QImage>
#include <QLabel>
#include <QLibraryInfo>
#include <QMetaObject>
#include <QQmlApplicationEngine>
#include <QQuickItem>
#include <QSize>
#include <QSvgRenderer>
#include <QVersionNumber>

class TestLabel : public QLabel {
    Q_OBJECT
public:
    Q_INVOKABLE QString greeting() const { return text(); }
};

int main(int argc, char *argv[]) {
    QApplication app(argc, argv);
    if (QLibraryInfo::version() != QVersionNumber::fromString(QStringLiteral(QT_VERSION_STR))) {
        qCritical() << "Qt headers and runtime versions differ";
        return 1;
    }
    if (QLibraryInfo::isDebugBuild() != bool(QT_TEST_DEBUG_BUILD)) {
        qCritical() << "The Qt runtime does not match the consumer build configuration";
        return 1;
    }

    QFile resource(QStringLiteral(":/offline-qt/message.txt"));
    if (!resource.open(QIODevice::ReadOnly) || resource.readAll().trimmed() != "Qt consumer test") {
        qCritical() << "Qt resource lookup failed";
        return 1;
    }

    TestLabel label;
    label.setText(QStringLiteral("Qt consumer test"));
    QString greeting;
    if (!QMetaObject::invokeMethod(&label, "greeting", Qt::DirectConnection,
                                   Q_RETURN_ARG(QString, greeting)) || greeting != label.text()) {
        qCritical() << "Qt meta-object invocation failed";
        return 1;
    }

    QImage image(4, 4, QImage::Format_RGB32);
    image.fill(Qt::red);
    if (image.pixelColor(0, 0) != QColor(Qt::red) || !QHostAddress(QHostAddress::LocalHost).isLoopback()) {
        qCritical() << "Qt Gui or Network check failed";
        return 1;
    }

    QQmlApplicationEngine engine;
    engine.loadFromModule(QStringLiteral("OfflineQt.Smoke"), QStringLiteral("SmokeItem"));
    const auto objects = engine.rootObjects();
    if (objects.size() != 1 || !qobject_cast<QQuickItem *>(objects.constFirst()) ||
        objects.constFirst()->objectName() != QStringLiteral("offlineQuickItem")) {
        qCritical() << "Qt Qml or Quick check failed";
        return 1;
    }

    const QByteArray svgData = "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"4\" height=\"4\">"
                               "<rect width=\"4\" height=\"4\"/></svg>";
    const QSvgRenderer svg(svgData);
    if (!svg.isValid() || svg.defaultSize() != QSize(4, 4)) {
        qCritical() << "Qt SVG check failed";
        return 1;
    }

    QAudioFormat audioFormat;
    audioFormat.setSampleRate(48000);
    audioFormat.setChannelCount(2);
    audioFormat.setSampleFormat(QAudioFormat::Int16);
    if (!audioFormat.isValid() || audioFormat.bytesPerFrame() != 4) {
        qCritical() << "Qt Multimedia check failed";
        return 1;
    }

    qInfo().noquote() << greeting << "with" << QGuiApplication::platformName();
    return 0;
}

#include "main.moc"
