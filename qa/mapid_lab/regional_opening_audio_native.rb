# Observations only. The Python harness physically walks the installed maps.
module BlueMapIDHostedRegionalAudioQA
  TRACKS = {
    1002=>"HGSS 104 New Bark Town", 1074=>"HGSS 107 Elms Lab", 1026=>"HGSS 109 Route 29",
    3000=>"BlueLab_Sinnoh_Twinleaf", 3001=>"BlueLab_Sinnoh_Twinleaf",
    3002=>"BlueLab_Sinnoh_Twinleaf", 3004=>"BlueLab_Sinnoh_Route201"
  }.freeze
  ROUTES = {
    "elm"=>[1002,:touch,1074,"JH_TOWN_TO_ELM_LAB",5,21],
    "bark"=>[1074,:touch,1002,nil,9,12],
    "route29"=>[1002,:seam,1026,nil,nil,nil],
    "downstairs"=>[3000,:touch,3001,"SN_BEDROOM_TO_1F",10,8],
    "mother"=>[3001,:action,3001,"SN_NPC_MOTHER",8,7],
    "twinleaf"=>[3001,:touch,3002,"SN_1F_TO_TWINLEAF",8,11],
    "route201"=>[3002,:seam,3004,nil,nil,nil]
  }.freeze
  DIRS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  @request = 1

  class << self
    def need(ok, message)
      raise message unless ok
    end

    def pos
      [$game_map.map_id, $game_player.x, $game_player.y]
    end

    def mark(key, value)
      BlueMapIDRegionalIdentityQA.mark(key, value)
    end

    def record_engine(point)
      r,m = point.self,point.method_id
      if point.event == :call && r.equal?($game_system) && m == :bgm_play_internal2
        @pending = point.binding.local_variable_get(:name)
        @completed = false
      elsif [:return,:c_return].include?(point.event) && r.equal?(Audio) && m == :bgm_play && @pending
        @completed = true
      elsif point.event == :return && r.equal?($game_system) && m == :bgm_play_internal2
        @played = @pending&.sub(/\AAudio\/BGM\//,"")&.sub(/\.ogg\z/i,"") if @completed
        @pending = nil
      elsif [:return,:c_return].include?(point.event) && r.equal?(Audio) && m == :bgm_stop
        @played = nil
      end
    end

    def observed_track(mid)
      expected = TRACKS[mid]
      return unless expected
      live = $game_map.instance_variable_get(:@map)
      active = BlueMusic.current_bgm
      active_name = active&.name&.sub(/\.ogg\z/i,"")
      selected = $game_map.bgm_name.sub(/\.ogg\z/i,"")
      return unless live && live.autoplay_bgm && live.bgm.name.sub(/\.ogg\z/i,"") == expected &&
                    [expected,expected+"_n"].include?(selected) && active_name == selected &&
                    active_name == @played && active.volume > 0 && $PokemonSystem.bgmvolume > 0
      file = "Audio/BGM/#{active_name}.ogg"
      return unless File.file?(file) && !File.symlink?(file)
      sample = Audio.bgm_pos
      return unless sample.is_a?(Numeric) && sample.finite? && sample >= 0
      @samples ||= {}
      @samples[mid] ||= [active_name,sample]
      first_name,first_pos = @samples[mid]
      if first_name == active_name && sample > first_pos
        mark("bgm_#{mid}","#{active_name}.ogg|autoplay=1|native_play=1|position_advanced=1")
      elsif first_name != active_name
        @samples[mid] = [active_name,sample]
      end
    end

    def target(name, from, kind, title, x, y)
      return nil if kind == :seam
      hits = $game_map.events.values.select do |e|
        e.map_id == from && [e.x,e.y] == [x,y] && (!title || e.name == title) &&
          (kind == :touch ? [1,2].include?(e.trigger) : e.trigger == 0)
      end
      need(hits.size == 1,"physical target invalid for #{name}")
      [x,y]
    end

    def plan(name, spec)
      from,kind,dest,title,x,y = spec
      return nil unless pos.first == from
      aim = target(name,from,kind,title,x,y)
      blocked = $game_map.events.values.filter_map do |e|
        [e.x,e.y] if [1,2].include?(e.trigger) || e.character_name.to_s != ""
      end.to_h { |tile| [tile,true] }
      here = pos[1,2]
      queue = [[here,[]]]
      seen = {here=>true}
      cursor = 0
      while cursor < queue.size
        cell,steps = queue[cursor]
        cursor += 1
        DIRS.each do |dir,(dx,dy)|
          nxt = [cell[0]+dx,cell[1]+dy]
          return [steps,dir] if nxt == aim
          if kind == :seam && !$game_map.valid?(*nxt)
            mapped = $map_factory.getFacingTileFromPos(from,cell[0],cell[1],dir)
            return [steps,dir] if mapped&.first == dest && $game_player.can_move_from_coordinate?(*cell,dir)
          end
          next if blocked[nxt] || seen[nxt] || !$game_map.valid?(*nxt)
          next unless $game_player.can_move_from_coordinate?(*cell,dir)
          seen[nxt] = true
          queue << [nxt,steps+[dir]]
        end
      end
      nil
    end

    def handle_route
      root = BlueMapIDRegionalIdentityQA::ROOT
      req = File.join(root,"audio-route-#{@request}.txt")
      return unless File.file?(req)
      nonce,name = File.binread(req).strip.split("|",2)
      need(nonce == BlueMapIDRegionalIdentityQA::NONCE,"unrelated physical route request")
      spec = ROUTES.fetch(name)
      itinerary = plan(name,spec)
      steps,direction = itinerary
      next_dir = Array(steps).first || direction
      mid,px,py = pos
      mapped = next_dir && $map_factory.getFacingTileFromPos(mid,px,py,next_dir)
      terrain = mapped && $map_factory.getTerrainTag(*mapped)
      can_move = next_dir && $game_player.can_move_in_direction?(next_dir)
      next_tile = [next_dir,Array(mapped).join(","),can_move,terrain&.id,terrain&.ledge].join(";")
      payload = [nonce,pos.join(","),$game_player.direction,Array(steps).join(","),direction,next_tile].join("|")
      path = File.join(root,"audio-path-#{@request}.txt")
      File.open(path+".tmp","wbx") { |file| file.write(payload) }
      File.rename(path+".tmp",path)
      @request += 1
    end

    def observer(point)
      record_engine(point) if defined?($game_system) && $game_system
      if point.event == :return && point.method_id == :actor &&
         defined?(BlueMapIDSinnohPrologueQA) && point.self.equal?(BlueMapIDSinnohPrologueQA) &&
         point.binding.local_variable_get(:name) == "SN_NPC_MOTHER"
        need(point.return_value.equal?(true),"Sinnoh mother dialogue did not finish")
        mark("sinnoh_mother","done")
      end
      if point.event == :return && point.method_id == :update &&
         point.self.equal?($scene) && point.self.is_a?(Scene_Map)
        return if $game_player.moving? || $game_player.jumping? || pbMapInterpreterRunning? ||
                  $game_temp.message_window_showing
        mid = pos.first
        need($player.party.empty? && SaveData.get_newest_save_slot.nil?,
             "audio-only proof unexpectedly touched a starter or save")
        mark("audio_arrived_#{mid}",pos.join(","))
        if @last_visit != mid
          @visits ||= Hash.new(0)
          @visits[mid] += 1
          @last_visit = mid
          mark("audio_visit_#{mid}_#{@visits[mid]}",pos.join(","))
        end
        observed_track(mid)
        handle_route
      end
    rescue StandardError => e
      File.binwrite(File.join(BlueMapIDRegionalIdentityQA::ROOT,"error.txt"),e.full_message)
      exit! 1
    end

    def install
      TRACE.enable
    end
  end

  TRACE = TracePoint.new(:call,:return,:c_return) { |point| observer(point) }
end

module BlueMapIDRegionalIdentityQA
  class << self
    alias regional_audio_install_base install
    def install
      regional_audio_install_base
      BlueMapIDHostedRegionalAudioQA.install
    end
  end
end
