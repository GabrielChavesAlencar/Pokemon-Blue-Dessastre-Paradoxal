# frozen_string_literal: true
require_relative "alola_primary_v01_lab_runtime"

module BlueAlolaV01Eclipse
  L=BlueAlolaPrimaryV01Lab
  A=BlueAlolaFirstHauPrimary
  MAP_EXIT=[6031,10,13].freeze
  ARM="BlueAlolaV01Eclipse.arm"
  SCENE="BlueAlolaV01Eclipse.after_exit"
  FIELD=:@blue_alola_v01_eclipse
  LINES=["Lillie: O céu escureceu... Será um eclipse?",
         "Kukui: Não havia eclipse previsto para hoje. Vamos avisar no Centro Pokémon."].freeze

  class << self
    attr_reader :last_result

    def expected
      input=L.context
      return nil unless input && L.guided?(input) && L.upgraded?
      old=L::P.expected(**input)
      old && old.merge("key"=>"alola:usum:route_01:eclipse","stage"=>"witnessed").freeze
    end

    def witnessed?
      key=expected
      key && $PokemonGlobal.instance_variable_get(FIELD)==key
    end

    def exit_commands?(list)
      L.exact_commands?(list,[355,201,355,0],[[ARM],[0,*L::OUT,2,0],[SCENE],[]])
    end

    def arm
      @armed=nil
      @last_result=:not_ready
      return unless A.position==MAP_EXIT && $game_player.direction==2 &&
        [$game_map.width,$game_map.height]==[20,16]
      door=L.actor?(1,L::EXIT_NAME,10,14,L::DOOR_MARKER)
      return unless door && door.opacity==0 && exit_commands?(door.list) && (receipt=expected)
      prior=$PokemonGlobal.instance_variable_get(FIELD)
      return @last_result=(prior==receipt ? :already_seen : :unavailable) if prior
      @last_result=:armed
      @armed=[receipt,pbMapInterpreter,$game_temp]
    end

    def tone_key(c)
      [c.red,c.green,c.blue,c.gray]
    end

    def announce(line)
      pbMessage(line)
    end

    def after_exit
      handoff=@armed
      @armed=nil
      return unless handoff
      receipt,interpreter,temp=handoff
      return @last_result=:unavailable unless interpreter.equal?(pbMapInterpreter) &&
        interpreter.running? && temp.equal?($game_temp) && !temp.player_transferring &&
        A.position==L::OUT && $game_player.direction==2 &&
        [$game_map.width,$game_map.height]==[68,65] && receipt==expected &&
        !$PokemonGlobal.instance_variable_get(FIELD)
      screen=$game_screen
      return @last_result=:unavailable unless screen && !screen.instance_variable_get(:@tone_timer_start)
      orig=screen.tone.clone
      red,green,blue,gray=tone_key(orig)
      dim=Tone.new([red-48,-255].max,[green-44,-255].max,[blue-24,-255].max,gray)
      return @last_result=:unavailable if tone_key(dim)==tone_key(orig)
      screen.start_tone_change(dim,8)
      pbWait(0.5)
      return @last_result=:unavailable unless tone_key(screen.tone)==tone_key(dim)
      LINES.each { |line| announce(line) }
      return @last_result=:unavailable unless A.position==L::OUT && receipt==expected && screen.equal?($game_screen)
      screen.start_tone_change(orig,8)
      pbWait(0.5)
      return @last_result=:unavailable unless tone_key(screen.tone)==tone_key(orig)
      $PokemonGlobal.instance_variable_set(FIELD,receipt)
      @last_result=:witnessed
    ensure
      if orig && screen.equal?($game_screen) && tone_key(screen.tone)!=tone_key(orig)
        screen.start_tone_change(orig,1)
        pbWait(0.1) if $scene.is_a?(Scene_Map)
      end
    end
  end
end
