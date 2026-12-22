/*
 * This file is part of the DSView project.
 * DSView is based on PulseView.
 *
 * Copyright (C) 2013 DreamSourceLab <support@dreamsourcelab.com>
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the Free Software
 * Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301 USA
 */

#ifndef DSVIEW_PV_MEASUREDOCK_H
#define DSVIEW_PV_MEASUREDOCK_H

#include <QDockWidget>
#include <QPushButton>
#include <QLabel>
#include <QRadioButton>
#include <QSlider>
#include <QGroupBox>
#include <QTableWidget>
#include <QCheckBox>
#include <QVector>
#include <QGridLayout>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QScrollArea>
#include <QElapsedTimer>
#include <QTimer>
#include <vector>

#include "../ui/dscombobox.h"
#include "../interface/icallbacks.h"
#include "../ui/xtoolbutton.h"
#include "../ui/uimanager.h"

namespace pv {

class SigSession;

namespace view {
    class Cursor;
    class View;
    class LogicSignal;
    class DecodeTrace;
}

namespace dock {

struct cursor_row_info
{
    XToolButton     *del_bt;
    QPushButton     *start_bt;
    QPushButton     *end_bt;
    QLabel          *r_label;
    QComboBox       *box;
    int             cursor1;
    int             cursor2;
    int             channelIndex;
};

struct cursor_opt_info
{ 
    XToolButton     *del_bt;
    QPushButton     *goto_bt;
    QLabel          *info_label;
    view::Cursor    *cursor;
};

struct pulse_row_info
{
    XToolButton     *del_bt;
    QComboBox       *box;
    QLabel          *high_label;
    QLabel          *low_label;

    // The selected signal: a channel, or the output of a decoder.
    int             channel;
    void            *decoder_key;

    // Search progress. It starts again when the data changes.
    bool            is_done;
    const void      *data;
    uint64_t        data_size;
    uint64_t        position;
    bool            level;
    bool            is_whole_pulse;

    // Index 0 is low, 1 is high. No pulse was found when longest is 0.
    uint64_t        shortest[2];
    uint64_t        longest[2];
};

struct row_list_item
{
    std::vector<cursor_row_info>   _dist_row_list;
    std::vector<cursor_row_info>   _edge_row_list;
    std::vector<cursor_opt_info>   _opt_row_list;
    int _mode_type;
};

#define MODE_ROWS_LENGTH    3

class MeasureDock : public QScrollArea, public IUiWindow
{
    Q_OBJECT

private:
    static const int Max_Measure_Limits = 15;
    static const int PulseSliceTime = 20; // ms of work per timer event
    static const int PulseWaitTime = 100; // ms between checks for the data

public:
    MeasureDock(QWidget *parent, pv::view::View &view, SigSession *session);
    ~MeasureDock();

    void reload();

private:
    void retranslateUi();
    void reStyle();

    //IUiWindow
    void UpdateLanguage() override;
    void UpdateTheme() override;
    void UpdateFont() override;

    void build_dist_pannel();
    void build_edge_pannel();
    void build_cursor_pannel();
    void build_pulse_pannel();

    void fill_pulse_selector(pulse_row_info &row);
    void restart_pulse(pulse_row_info &row);
    void add_pulse(pulse_row_info &row, bool level, uint64_t length);
    void show_pulse(pulse_row_info &row);
    bool search_channel_pulses(pulse_row_info &row, const QElapsedTimer &slice_timer);
    bool search_decoder_pulses(pulse_row_info &row, const QElapsedTimer &slice_timer);
    view::LogicSignal* find_logic_signal(int channel);
    view::DecodeTrace* find_wave_trace(void *decoder_key);

private:
    QComboBox* create_probe_selector(QWidget *parent);
    void update_probe_selector(QComboBox *selector);
    void adjusLabelSize();
    void adjust_form_size(QWidget *wid);
    row_list_item* get_mode_rows();

private slots:
    void goto_cursor();
    void add_dist_measure();
    void del_dist_measure();
    void add_edge_measure();
    void del_edge_measure();   
    void update_dist();
    void update_edge();
    void update_cursor_info();
    void set_cursor_btn_color(QPushButton *btn);
    void set_cursor_btn_color(QPushButton *btn, QColor cursorColor, QColor bkColor, bool isCursor);
    
    void popup_all_coursors();
    void set_sel_cursor();
    void del_cursor();   
    void on_edge_channel_selected();
    void add_pulse_measure();
    void del_pulse_measure();
    void on_pulse_signal_selected();
    void on_pulse_timer();

public slots:   
    void cursor_update();
    void cursor_moving();
    void reCalc();
    void measure_updated();
    void update_pulse_signals();
    void restart_pulses();

private:
    SigSession *_session;
    view::View &_view;

    QWidget *_widget;
    QGroupBox *_mouse_groupBox;
    QCheckBox *_fen_checkBox;
    QLabel *_width_label;
    QLabel *_period_label;
    QLabel *_freq_label;
    QLabel *_duty_label;
    QLabel *_add_dec_label;
    QGridLayout *_dist_layout;
    QGroupBox *_dist_groupBox;
    XToolButton *_dist_add_btn;
    QGridLayout *_edge_layout;
    QGroupBox *_edge_groupBox;
    XToolButton *_edge_add_btn;
    QPushButton *_sel_btn;
    QWidget     *_dist_pannel;
    QWidget     *_edge_pannel;
    QGridLayout *_pulse_layout;
    QGroupBox   *_pulse_groupBox;
    XToolButton *_pulse_add_btn;
    QWidget     *_pulse_pannel;
    QTimer      _pulse_timer;
    std::vector<pulse_row_info> _pulse_row_list;

    QGridLayout     *_cursor_layout;
    QGroupBox       *_cursor_groupBox;

    row_list_item   _mode_rows[MODE_ROWS_LENGTH];

    QLabel *_channel_label;
    QLabel *_edge_label;
    QLabel *_time_label;
    QLabel *_w_label;
    QLabel *_p_label;
    QLabel *_f_label;
    QLabel *_d_label;
    bool    _bSetting;
};

} // namespace dock
} // namespace pv

#endif // DSVIEW_PV_MEASUREDOCK_H
