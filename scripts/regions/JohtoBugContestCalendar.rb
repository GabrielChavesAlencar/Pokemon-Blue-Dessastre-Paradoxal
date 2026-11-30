# J20 informational National Park calendar. No registration, event scheduling,
# global hook, save state, music or stock bug contest state initialization.
module BlueJohtoBugContestCalendar
  DAYS = [2, 4, 6].freeze

  def self.read(map_id, event_id, x, y, stand_x, stand_y)
    return false unless [map_id, event_id, x, y, stand_x, stand_y].all? { |n| n.is_a?(Integer) } &&
                        map_id > 0 && event_id > 0 && [x, y, stand_x, stand_y].all? { |n| n >= 0 } &&
                        (x - stand_x).abs + (y - stand_y).abs == 1 &&
                        defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state &&
                        $game_map && $game_map.map_id == map_id &&
                        $game_player && $game_player.respond_to?(:pbFacingEvent)
    board = $game_map.events[event_id]
    return false unless board && board.name == "JH_J20_PARK_CALENDAR_#{event_id}" &&
                        board.x == x && board.y == y &&
                        $game_player.x == stand_x && $game_player.y == stand_y &&
                        $game_player.pbFacingEvent(true).equal?(board)
    day = weekday
    pbMessage(_INTL("Concurso de Captura de Insetos: terça, quinta e sábado."))
    if day
      if DAYS.include?(day)
        pbMessage(_INTL("Hoje consta no calendário do concurso. Este quadro não faz inscrições."))
      else
        until_next = DAYS.map { |event_day| (event_day - day) % 7 }.min
        title = case (day + until_next) % 7
                when 2 then _INTL("terça-feira")
                when 4 then _INTL("quinta-feira")
                when 6 then _INTL("sábado")
                end
        if until_next == 1
          pbMessage(_INTL("Próximo dia previsto: amanhã, {1}. Este quadro não faz inscrições.", title))
        else
          pbMessage(_INTL("Próximo dia previsto: {1}, em {2} dias. Este quadro não faz inscrições.",
                          title, until_next))
        end
      end
    else
      pbMessage(_INTL("O relógio não informou o dia de hoje. Este quadro não faz inscrições."))
    end
    true
  end

  def self.weekday
    return nil unless respond_to?(:pbGetTimeNow, true)
    date = pbGetTimeNow
    return nil unless date.is_a?(Time)
    value = date.wday
    value if (0..6).cover?(value)
  end
  private_class_method :weekday
end
