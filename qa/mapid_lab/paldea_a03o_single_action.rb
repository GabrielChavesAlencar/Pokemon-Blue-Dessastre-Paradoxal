# Hosted QA only. No automatic event, save, or title hook.
module PaldeaA03oSingleAction
  INTRO=PaldeaA03nPhysicalIntro
  CAPS={8027=>{401=>[17,19,394,391].freeze,402=>[26,3,394,391].freeze,
               403=>[26,25,394,0].freeze}.freeze,
        8000=>{404=>[10,11,1994,0].freeze}.freeze}.freeze

  class Transaction
    def initialize(order,id,adapter)
      @order,@id,@adapter=order,id,adapter
      @armed=false
      @used=false
    end
    def observe(id,pose)
      return false unless @armed && @id==id && !@attempted && @adapter.owner?(id) && pose==@adapter.pose
      @attempted=true
      begin
        yield
        @receipt=pose.dup.freeze
        true
      rescue StandardError => e
        # Allow the native interpreter to reach its final command.
        @error=e
        false
      end
    end
    def unsafe?
      @unsafe==true
    end
    def drive
      return false if @used || @order.next_id!=@id || !@adapter.ready?
      @used=true
      before=@adapter.snapshot
      begin
        @armed=true
        @adapter.arm
        @adapter.run_action
      ensure
        @armed=false
        @unsafe=true  # any failure during cleanup poisons this QA session
        @adapter.restore
        @unsafe=!@adapter.ready? || @adapter.snapshot!=before
      end
      raise @error if @error
      return false unless @receipt && !unsafe?
      @order.accept(@id,@receipt) { }
    end
  end

  class NativeAction
    def initialize(id,watch)
      @id,@watch=id,watch
      @map_id,@ax,@ay,@x,@y,@dir,@graphics,@tile=INTRO::ROWS.fetch(id)
      @event=$game_map.events[id]
      @interp=pbMapInterpreter
      @flags=$game_self_switches.instance_variable_get(:@data)
      @flag=[@map_id,id,"C"]
      @touched=false
    end
    def need(ok,message)
      raise "Paldea QA one Action: #{message}" unless ok
    end
    def pose
      [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]
    end
    def table
      $game_map.instance_variable_get(:@map).data
    end
    def owners
      INTRO::ROWS.map { |id,row| [row[0],id,"C"] }
    end
    def door_keys
      CAPS.flat_map { |m,rows| rows.keys.map { |id| [m,id,"D"] } }
    end
    def commands(e)
      e.list.map { |cmd| [cmd.code,cmd.indent,cmd.parameters] }
    end
    def dormant(e)
      e && !e.starting && e.trigger==0 && e.tile_id==0 && e.character_name.to_s.empty? &&
        commands(e)==[[0,0,[]]]
    end
    def caps_cold?
      return false if door_keys.any? { |k| @flags.key?(k) }
      CAPS.fetch(@map_id).all? do |id,(x,y,wall,upper)|
        d=$game_map.events[id]
        dormant(d) && [d.x,d.y]==[x,y] && table[x,y,1]==wall && table[x,y,2]==upper
      end
    end
    def ready?
      return false unless ENV["GITHUB_ACTIONS"]=="true" && ENV["RUNNER_ENVIRONMENT"]=="github-hosted" &&
        ENV["GITHUB_REPOSITORY"]=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" &&
        ENV["BLUE_PALDEA_HOME_PROLOGUE_QA"]=="1" &&
        PaldeaA03lHomeNative.intro_ids.include?(@id) && @map_id==8027 &&
        $scene.is_a?(Scene_Map) && $player.object_id==@watch[0] && $player.party.empty? &&
        File.realpath(SaveData::SAVE_DIR).casecmp?(@watch[1]) && Dir.empty?(@watch[1]) && !$DEBUG &&
        !$game_player.through && !$game_temp.player_transferring && !$game_temp.in_battle &&
        $game_temp.common_event_id==0 && @flags.is_a?(Hash) && pose==[@map_id,@x,@y,@dir] &&
        !@interp.running? && @event && [@event.x,@event.y]==[@ax,@ay]
      eids=PaldeaA03lHomeNative.intro_ids
      $game_map.events.keys.sort==(eids+CAPS.fetch(@map_id).keys).sort &&
        owners.none? { |k| @flags.key?(k) } && eids.all? { |k| dormant($game_map.events[k]) } && caps_cold?
    end
    def snapshot
      Marshal.dump([$player.party,$player.money,$player.badge_count,$bag,$PokemonGlobal.blue_regions,
        [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY,$PokemonGlobal.pokecenterDirection],
        pose,@flags,table,@event.direction,@event.character_name,@event.tile_id])
    end
    def owns_interpreter?(id)
      @interp.running? && @interp.instance_variable_get(:@event_id)==id && @interp.get_self.equal?(@event)
    end
    def owner?(id)
      id==@id && @touched && owns_interpreter?(id) && @flags[@flag]==true &&
         owners.reject { |k| k==@flag }.none? { |k| @flags.key?(k) } && caps_cold?
    end
    def arm
      need(ready?,"profile, pose, cold pages or switches changed before arm")
      @touched=true
      $game_self_switches[@flag]=true
      @event.refresh
      need(@event.trigger==0 && @event.tile_id==@tile && @event.character_name.to_s==@graphics &&
           commands(@event)==[[355,0,["PaldeaA03nPhysicalIntro.contact(#{@id})"]],[0,0,[]]],
           "armed page contains an unexpected operation")
      if @id==453
        over=@event.method(:over_trigger?)
        stock=@event.method(:__hotfixes__over_trigger?)
        need(over.owner==Game_Event && over.source_location==["[v21.1 Hotfixes] Misc bug fixes.rb",547] &&
             stock.owner==Game_Event && stock.source_location==["Section045",133] &&
             table[@ax,@ay,1]==526 && !@event.over_trigger?,
             "desk must be a solid front Action through the real stock + Hotfixes behavior")
      end
    end
    def run_action
      # Same front-action detector called by stock Scene_Map on Use.
      need($game_player.check_event_trigger_there([0]),"native front Action did not start")
      need($game_map.events.values.select(&:starting)==[@event],"wrong or multiple events started")
      @interp.setup_starting_event
      need(owner?(@id),"interpreter selected a competing scene")
      deadline=System.uptime+8
      while @interp.running?
        @interp.update
        need(System.uptime<deadline || !@interp.running?,"single native Action did not finish")
        Graphics.update if @interp.running?
      end
    end
    def restore
      return unless @touched
      begin
        # Only the instrumented event can be terminated if its own script
        # fails. Never clear unrelated interpreter state or switches.
        @interp.send(:command_end) if owns_interpreter?(@id)
      ensure
        @event.clear_starting
        @flags.delete(@flag)
        @event.refresh
        @touched=false
      end
    end
  end
end
