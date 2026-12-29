#pragma once

#include <QAbstractButton>
#include <QAction>
#include <QApplication>
#include <QColor>
#include <QComboBox>
#include <QEvent>
#include <QFont>
#include <QGraphicsOpacityEffect>
#include <QHBoxLayout>
#include <QLabel>
#include <QLinearGradient>
#include <QList>
#include <QPainter>
#include <QPainterPath>
#include <QPolygonF>
#include <QPropertyAnimation>
#include <QPushButton>
#include <QRandomGenerator>
#include <QResizeEvent>
#include <QSizePolicy>
#include <QTimer>
#include <QToolButton>
#include <QVBoxLayout>
#include <QWidget>
#include <QtMath>

namespace BountyUI {

class SnowOverlay final : public QWidget {
    struct Flake {
        QPointF position;
        qreal speed;
        qreal size;
        qreal drift;
        qreal phase;
        int alpha;
    };

public:
    explicit SnowOverlay(QWidget* parent)
        : QWidget(parent), m_timer(new QTimer(this))
    {
        setAttribute(Qt::WA_TransparentForMouseEvents);
        setAttribute(Qt::WA_NoSystemBackground);
        setAttribute(Qt::WA_TranslucentBackground);
        setAutoFillBackground(false);
        setGeometry(parent->rect());
        parent->installEventFilter(this);

        auto* random = QRandomGenerator::global();
        const int area = qMax(1, width());
        for (int i = 0; i < 105; ++i) {
            Flake flake;
            flake.position = QPointF(random->generateDouble() * area,
                                     random->generateDouble() * qMax(1, height()));
            flake.speed = 0.65 + random->generateDouble() * 1.65;
            flake.size = 0.8 + random->generateDouble() * 2.0;
            flake.drift = 0.25 + random->generateDouble() * 0.85;
            flake.phase = random->generateDouble() * 6.283185307;
            flake.alpha = 75 + random->bounded(150);
            m_flakes.push_back(flake);
        }

        connect(m_timer, &QTimer::timeout, this, [this] { advanceSnow(); });
        m_timer->start(33);
    }

protected:
    bool eventFilter(QObject* watched, QEvent* event) override
    {
        if (watched == parentWidget() && event->type() == QEvent::Resize) {
            setGeometry(parentWidget()->rect());
            raise();
        }
        return QWidget::eventFilter(watched, event);
    }

    void paintEvent(QPaintEvent*) override
    {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        painter.setPen(Qt::NoPen);

        for (const auto& flake : m_flakes) {
            QColor snow(244, 247, 252, flake.alpha);
            painter.setBrush(snow);
            painter.drawEllipse(flake.position, flake.size, flake.size);
            if (flake.size > 2.0) {
                painter.setPen(QPen(QColor(255, 255, 255, flake.alpha / 2), 0.8));
                painter.drawLine(flake.position + QPointF(-flake.size, -flake.size),
                                 flake.position + QPointF(flake.size, flake.size));
                painter.setPen(Qt::NoPen);
            }
        }
    }

private:
    void advanceSnow()
    {
        auto* random = QRandomGenerator::global();
        const qreal bottom = height() + 8.0;
        for (auto& flake : m_flakes) {
            flake.phase += 0.025;
            flake.position.rx() += qSin(flake.phase) * flake.drift;
            flake.position.ry() += flake.speed;
            if (flake.position.y() > bottom) {
                flake.position.setY(-8.0);
                flake.position.setX(random->generateDouble() * qMax(1, width()));
            }
            if (flake.position.x() < -6.0) flake.position.setX(width() + 5.0);
            if (flake.position.x() > width() + 6.0) flake.position.setX(-5.0);
        }
        update();
    }

    QTimer* m_timer;
    QList<Flake> m_flakes;
};

class IntroOverlay final : public QWidget {
public:
    explicit IntroOverlay(QWidget* parent) : QWidget(parent), m_timer(new QTimer(this))
    {
        setAttribute(Qt::WA_TransparentForMouseEvents);
        setAttribute(Qt::WA_NoSystemBackground);
        setAttribute(Qt::WA_TranslucentBackground);
        setAutoFillBackground(false);
        setGeometry(parent->rect());
        parent->installEventFilter(this);
    }

    void begin()
    {
        setGeometry(parentWidget()->rect());
        show();
        raise();

        auto* opacity = new QGraphicsOpacityEffect(this);
        opacity->setOpacity(1.0);
        setGraphicsEffect(opacity);

        connect(m_timer, &QTimer::timeout, this, [this] {
            m_phase = (m_phase + 0.035) % 1.0;
            update();
        });
        m_timer->start(30);

        QTimer::singleShot(1120, this, [this, opacity] {
            auto* fade = new QPropertyAnimation(opacity, "opacity", this);
            fade->setDuration(430);
            fade->setStartValue(1.0);
            fade->setEndValue(0.0);
            fade->setEasingCurve(QEasingCurve::OutCubic);
            connect(fade, &QPropertyAnimation::finished, this, [this] {
                m_timer->stop();
                deleteLater();
            });
            fade->start(QAbstractAnimation::DeleteWhenStopped);
        });
    }

protected:
    bool eventFilter(QObject* watched, QEvent* event) override
    {
        if (watched == parentWidget() && event->type() == QEvent::Resize)
            setGeometry(parentWidget()->rect());
        return QWidget::eventFilter(watched, event);
    }

    void paintEvent(QPaintEvent*) override
    {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        painter.fillRect(rect(), QColor(7, 8, 11, 247));

        const qreal centerX = width() / 2.0;
        const qreal centerY = height() / 2.0;
        const int logoSize = 68;
        const QRect logoRect(qRound(centerX - logoSize / 2.0), qRound(centerY - 112),
                             logoSize, logoSize);

        painter.setPen(Qt::NoPen);
        painter.setBrush(QColor(246, 247, 249));
        painter.drawRoundedRect(logoRect, 17, 17);
        painter.setPen(QColor(10, 11, 14));
        QFont markFont(QStringLiteral("Segoe UI"), 39, QFont::Black);
        painter.setFont(markFont);
        painter.drawText(logoRect, Qt::AlignCenter, QStringLiteral("B"));

        painter.setPen(QColor(249, 250, 252));
        QFont titleFont(QStringLiteral("Segoe UI"), 22, QFont::Bold);
        painter.setFont(titleFont);
        painter.drawText(QRectF(0, centerY - 24, width(), 38), Qt::AlignCenter,
                         QStringLiteral("BOUNTY LAUNCHER"));

        painter.setPen(QColor(164, 171, 183));
        QFont subFont(QStringLiteral("Segoe UI"), 9, QFont::DemiBold);
        painter.setFont(subFont);
        painter.drawText(QRectF(0, centerY + 18, width(), 22), Qt::AlignCenter,
                         QStringLiteral("ПОДГОТОВКА ИГРОВОГО ПРОСТРАНСТВА"));

        const qreal barWidth = qMin(250.0, width() * 0.42);
        const QRectF bar(centerX - barWidth / 2.0, centerY + 68, barWidth, 3.5);
        painter.setBrush(QColor(65, 70, 80));
        painter.drawRoundedRect(bar, 2, 2);
        QRectF progress = bar;
        progress.setWidth(barWidth * (0.18 + 0.82 * m_phase));
        painter.setBrush(QColor(245, 246, 248));
        painter.drawRoundedRect(progress, 2, 2);
    }

private:
    QTimer* m_timer;
    qreal m_phase = 0.0;
};

class InteractionFilter final : public QObject {
public:
    void actionTriggered()
    {
        if (!m_buttonWasPressed)
            QApplication::beep();
    }

protected:
    bool eventFilter(QObject* watched, QEvent* event) override
    {
        if (event->type() == QEvent::MouseButtonPress) {
            if (auto* button = qobject_cast<QAbstractButton*>(watched)) {
                if (button->isEnabled()) {
                    m_buttonWasPressed = true;
                    QTimer::singleShot(420, this, [this] { m_buttonWasPressed = false; });
                    QApplication::beep();
                    pulse(button);
                }
            }
        }
        return QObject::eventFilter(watched, event);
    }

private:
    bool m_buttonWasPressed = false;

    static void pulse(QAbstractButton* button)
    {
        auto* effect = qobject_cast<QGraphicsOpacityEffect*>(button->graphicsEffect());
        if (!effect) {
            effect = new QGraphicsOpacityEffect(button);
            button->setGraphicsEffect(effect);
        }
        effect->setOpacity(1.0);

        auto* animation = new QPropertyAnimation(effect, "opacity", button);
        animation->setDuration(155);
        animation->setStartValue(1.0);
        animation->setKeyValueAt(0.38, 0.68);
        animation->setEndValue(1.0);
        animation->setEasingCurve(QEasingCurve::OutCubic);
        animation->start(QAbstractAnimation::DeleteWhenStopped);
    }
};

class HeroPanel final : public QWidget {
public:
    explicit HeroPanel(QAction* createAction, QWidget* parent = nullptr)
        : QWidget(parent)
    {
        setObjectName(QStringLiteral("bountyHeroPanel"));
        setMinimumHeight(156);
        setMaximumHeight(156);
        setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Fixed);

        auto* layout = new QHBoxLayout(this);
        layout->setContentsMargins(28, 17, 26, 17);
        layout->setSpacing(18);

        auto* copy = new QVBoxLayout();
        copy->setSpacing(5);

        auto* eyebrow = new QLabel(QStringLiteral("BOUNTY GAMING  /  MINECRAFT JAVA"), this);
        eyebrow->setObjectName(QStringLiteral("bountyHeroEyebrow"));
        auto* title = new QLabel(QStringLiteral("ТВОЙ МИР. ТВОИ ПРАВИЛА."), this);
        title->setObjectName(QStringLiteral("bountyHeroTitle"));
        title->setWordWrap(true);
        auto* subtitle = new QLabel(
            QStringLiteral("Создавай сборки, выбирай версии и запускай игру в пару кликов."), this);
        subtitle->setObjectName(QStringLiteral("bountyHeroSubtitle"));
        subtitle->setWordWrap(true);

        copy->addWidget(eyebrow);
        copy->addWidget(title);
        copy->addWidget(subtitle);
        copy->addStretch(1);
        layout->addLayout(copy, 1);

        auto* button = new QToolButton(this);
        button->setObjectName(QStringLiteral("bountyHeroLaunchButton"));
        button->setText(QStringLiteral("СОЗДАТЬ СБОРКУ"));
        button->setCursor(Qt::PointingHandCursor);
        button->setToolButtonStyle(Qt::ToolButtonTextOnly);
        button->setMinimumSize(178, 46);
        button->setMaximumHeight(46);
        if (createAction) {
            connect(button, &QToolButton::clicked, this, [createAction] {
                createAction->trigger();
            });
        }
        layout->addWidget(button, 0, Qt::AlignVCenter);
    }

protected:
    void paintEvent(QPaintEvent*) override
    {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);

        QLinearGradient background(0, 0, width(), height());
        background.setColorAt(0.0, QColor(27, 30, 37));
        background.setColorAt(0.55, QColor(19, 22, 28));
        background.setColorAt(1.0, QColor(11, 13, 18));

        QPainterPath panelPath;
        panelPath.addRoundedRect(QRectF(rect()).adjusted(0.5, 0.5, -0.5, -0.5), 18, 18);
        painter.fillPath(panelPath, background);
        painter.setPen(QPen(QColor(255, 255, 255, 18), 1.0));
        painter.drawPath(panelPath);

        painter.save();
        painter.setClipPath(panelPath);
        const QPointF origin(width() - 172.0, height() * 0.54);
        drawCube(painter, origin + QPointF(0, 0), 72, 0.36);
        drawCube(painter, origin + QPointF(-72, 26), 43, 0.22);
        drawCube(painter, origin + QPointF(78, -31), 37, 0.20);

        painter.setPen(QPen(QColor(255, 255, 255, 17), 1.0));
        for (int i = 0; i < 8; ++i) {
            const qreal x = width() - 310 + i * 27;
            painter.drawLine(QPointF(x, 0), QPointF(x + 76, height()));
        }

        painter.setPen(Qt::NoPen);
        for (int i = 0; i < 20; ++i) {
            const qreal x = width() - 270 + ((i * 47) % 245);
            const qreal y = 12 + ((i * 29) % qMax(1, height() - 24));
            painter.setBrush(QColor(255, 255, 255, 24 + (i % 3) * 8));
            painter.drawRect(QRectF(x, y, 2.4, 2.4));
        }
        painter.restore();
    }

private:
    static void drawCube(QPainter& painter, const QPointF& center, qreal size, qreal opacity)
    {
        const qreal half = size / 2.0;
        const QPointF top(center.x(), center.y() - half * 0.72);
        const QPointF left(center.x() - half, center.y() - half * 0.25);
        const QPointF right(center.x() + half, center.y() - half * 0.25);
        const QPointF middle(center.x(), center.y() + half * 0.20);
        const QPointF bottomLeft(center.x() - half, center.y() + half * 0.72);
        const QPointF bottomRight(center.x() + half, center.y() + half * 0.72);

        painter.setPen(QPen(QColor(255, 255, 255, qRound(30 * opacity)), 1.0));
        QPolygonF topFace;
        topFace << top << right << middle << left;
        QPolygonF leftFace;
        leftFace << left << middle << bottomLeft << QPointF(center.x(), center.y() + half * 1.15);
        QPolygonF rightFace;
        rightFace << middle << right << bottomRight << QPointF(center.x(), center.y() + half * 1.15);

        painter.setBrush(QColor(220, 225, 235, qRound(82 * opacity)));
        painter.drawPolygon(topFace);
        painter.setBrush(QColor(145, 153, 167, qRound(68 * opacity)));
        painter.drawPolygon(leftFace);
        painter.setBrush(QColor(90, 99, 114, qRound(82 * opacity)));
        painter.drawPolygon(rightFace);
    }
};

}  // namespace BountyUI
