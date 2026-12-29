# Candidate campaign logic; explicit mount only. No hooks on require.
module MapIDGalarSixthEighthGyms
  VERSION = 94
  STATE = :@mapid_galar_gym6_8_v1
  class Campaign
    attr_reader :spec, :actors
    def initialize(host, spec, catalog, mount)
      @host, @spec, @catalog, @mount = host, spec, catalog, mount
      raise "invalid spec" unless spec["schema"] == 1
      @rows = catalog.fetch("rows").each_with_object({}){|r,h|h[r.fetch("id")]=r}
      @actors = mount.fetch("actors").each_with_object({}){|r,h|
        k=[r.fetch("map"),r.fetch("eid")]
        raise "duplicate actor id" if h.key?(k)
        h[k]=r
      }
      @events = spec.fetch("events").each_with_object({}){|r,h|h[r.fetch("key")]=r}
      mount.fetch("ordinary_events",[]).each{|r|raise "duplicate event key" if @events.key?(r["key"]); @events[r.fetch("key")] = r}
      @events.each_value{|r|Array(r["ids"]).each{|id|@rows.fetch(id)}}
      @busy=false
    end
    def state
      return nil unless @host.context? && @host.g5_complete?
      owner=@host.owner
      variant=@host.variant
      return nil unless owner && @spec["variant"].key?(variant)
      s=@host.state_get(STATE)
      if s.nil?
        s={owner:owner,variant:variant,flags:{},wins:{},rewards:{},maze:0}
        @host.state_set(STATE,s)
      end
      return nil unless s.is_a?(Hash) && s[:owner]==owner && s[:variant]==variant &&
         [:flags,:wins,:rewards].all?{|k|s[k].is_a?(Hash)} && (0..3).include?(s[:maze])
      s
    end
    def won?(key,s=state); !!(s && s[:wins][key]==true);end
    def allowed?(key,s=state)
      return false unless s
      return true if key.nil? || key=="g5"
      case key
      when "maze6_done" then s[:maze]==3 && s[:flags]["register6"]==true
      when "water_mode" then water_mode?(s)
      when "badge6","badge7","badge8"
        n=key[-1].to_i
        boss=n==6 ? "boss6_"+(s[:variant]=="sword" ? "gordie" : "melony") : n==7 ? "boss7_piers" : "boss8_raihan"
        badge=n==6 ? @spec["variant"][s[:variant]]["badge"] : n==7 ? "DARK" : "DRAGON"
        won?(boss,s) && @host.regional_badge?(badge)
      else
        s[:flags][key]==true || won?(key,s)
      end
    end
    def dragon_badge?; allowed?("badge8"); end
    def complete?
      s=state
      allowed?("badge8",s) && s[:flags]["arrival_wyndon"]==true
    end
    def water_mode?(s=state)
      !!(s && s[:flags]["doctor_bike"]==true && won?("yell_doctor",s) && @host.has_land_bike?)
    end
    def ride_water?(map, terrain, s=state)
      return false unless water_mode?(s) && @host.current_region=="GALAR"
      return false unless map==@host.map_id && @host.active_water_tile?(map,terrain)
      Array(@mount["water_maps"]).include?(map)
    end
    def visible?(key,s=state)
      e=@events[key]
      return false unless s && e && (!e["variant"] || e["variant"]==s[:variant])
      return false unless allowed?(e["gate"],s)
      return false if e["daily"] && !@host.champion?
      return false if e["type"]=="scene" && s[:flags][key]==true
      return false if e["type"]=="battle" && !e["daily"] && won?(key,s) && (e["block"] || %w[hop_route7 hop_bath marnie_route9 yell_doctor].include?(key))
      true
    end
    def resolve_rows(e,s)
      group=e["group"]
      ids=group ? @catalog.fetch("atomic_groups").fetch(group).fetch("members") : e.fetch("ids")
      rows=ids.map{|id|@rows.fetch(id)}
      out=rows.select{|r|(r["edition"]=="both" || r["edition"]==s[:variant]) && (!r["player_starter"] || r["player_starter"]==@host.starter)}
      raise "ambiguous or missing battle #{e['key']}" unless out.size==(group ? 2 : 1)
      out
    end
    def earned_badge(e,s)
      n=e["boss"]
      return true unless n && won?(e["key"],s)
      reward=n==6 ? @spec["variant"].fetch(s[:variant]) : n==7 ? {"badge"=>"DARK","tm"=>"GALAR_TM85_SNARL"} : {"badge"=>"DRAGON","tm"=>"GALAR_TM99_BREAKINGSWIPE"}
      # Native owner-scoped badge, not direct generic count. Retry pending inventory independently.
      return false unless @host.regional_badge?(reward["badge"]) || @host.grant_regional_badge(reward["badge"],e["key"])
      k=e["key"]+":tm"
      unless s[:rewards][k]
        return false unless @host.give_item_once(reward["tm"].to_sym,k)
        s[:rewards][k]=true
      end
      true
    end
    def interact(interpreter)
      s=state
      return false if @busy || !s || @host.in_battle_or_transfer?
      k=[@host.map_id,@host.interpreter_event_id(interpreter)]
      a=@actors[k];return false unless a && @host.contact?(interpreter,a)
      e=@events[a.fetch("key")]
      return false unless e && visible?(e["key"],s)
      key=e["key"]
      @busy=true
      begin
        case e["type"]
        when "battle"
          if e["daily"]
            return false unless @host.champion?
            return false if s[:wins][key]==@host.today
          elsif won?(key,s)
            return earned_badge(e,s)
          end
          return false if e["maze"] && s[:maze]<e["maze"]-1
          unless @host.party_ready?(e["force"]=="double" ? 2 : 1)
            @host.double_party_feedback if e["force"]=="double" && @host.respond_to?(:double_party_feedback)
            return false
          end
          rows=resolve_rows(e,s)
          opts={format:e["force"]||"preferred",dynamax:e["dmax"]==true,gigantamax:e["gmax"]==true,weather:e["weather_reference"],group:e["group"],event_key:key,retry_kind:e["boss"] || (key.start_with?("course6_") ? 6 : key.start_with?("course8_") ? 8 : key.start_with?("yell_spike_") ? 7 : nil),venue:e["boss"]==7 ? :none : e["boss"] ? :gym : :ordinary}
          # Host must return explicit native decision 1, never boolean or a simulated flag.
          return false unless @host.native_battle(rows,opts)==1 && state.equal?(s)
          s[:wins][key]=e["daily"] ? @host.today : true
          earned_badge(e,s)
        when "scene"
          return true if s[:flags][key]
          return false if key=="doctor_bike" && !@host.has_land_bike?
          # Host presents dialogue/animation; cancellation is not completion.
          return false unless @host.scene(e["text"],key)
          s[:flags][key]=true
          true
        when "reward"
          return true if s[:rewards][key]
          return false unless @host.give_item_once(e["item"].to_sym,key)
          s[:rewards][key]=true
          true
        when "transfer"
          return false unless @host.transfer_validated(e["target"])
          s[:flags][key]=true
          true
        end
      ensure
        @busy=false
        @host.refresh_events if @host.respond_to?(:refresh_events)
      end
    end
    # Called only after player actually moves, not by scripted event action.
    def step
      s=state;return false unless s && s[:flags]["register6"] && !@busy && !@host.in_battle_or_transfer?
      map=@spec["variant"].fetch(s[:variant]).fetch("course")
      return false if @host.map_id!=map
      m=@mount.fetch("mazes").fetch(map.to_s)
      pos=@host.player_xy
      stage=s[:maze]
      return true if stage>=3
      cp=m.fetch("checkpoints")
      pits=m.fetch("hazards")
      if pits.include?(pos)
        # Preserve progress, return to previous safe platform. No arbitrary map travel.
        return @host.transfer_validated([map,*cp.fetch(stage),8])
      end
      near=pits.map{|xy|(xy[0]-pos[0]).abs+(xy[1]-pos[1]).abs}.min
      @host.detector_feedback(near && near<=3 ? near : nil,stage==2,s[:variant])
      if pos==cp.fetch(stage+1)
        s[:maze]+=1
        @host.maze_clear(stage+1)
      end
      true
    end
    def record_native_arrival
      s=state
      return false unless s && allowed?("badge8",s) && s[:flags]["train_wyndon"]==true && @host.map_id==7010 && @host.player_xy==[27,58]
      s[:flags]["arrival_wyndon"]=true
      true
    end
    def gate?(guard);allowed?(guard);end
    def actor_visible?(key);visible?(key);end
  end
end

