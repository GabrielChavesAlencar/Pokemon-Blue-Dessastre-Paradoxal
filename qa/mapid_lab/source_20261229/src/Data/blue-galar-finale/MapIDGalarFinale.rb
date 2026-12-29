# encoding: UTF-8
# INACTIVE; no automatic hook, register or mutation. Pass a verified native host
# and signed role/contact mapping only after Galar 8th badge integration.
require "json"
module MapIDGalarFinale
  SCHEMA=1
  STATE=:@mapid_galar_finale_v1
  HEROES=%w[ZACIAN ZAMAZENTA].freeze
  STARTERS=%w[GROOKEY SCORBUNNY SOBBLE].freeze
  EDITIONS=%w[sword shield].freeze
  KINDS=[:scene,:trainer,:multi,:wild,:choice,:title,:gift].freeze
  ACTIONS = [
    [:enter_wyndon,:scene,:route10,[],:arrive_wyndon],
    [:register,:scene,:wyndon_lobby,[:enter_wyndon],:register_cup],
    [:dream_ball,:gift,:wyndon_lobby,[:register],:DREAMBALL],
    [:locker_semis,:scene,:wyndon_locker,[:register],:semis_ready],
    [:marnie,:trainer,:wyndon_arena,[:locker_semis],"marnie_semi"],
    [:hop_semis,:trainer,:wyndon_arena,[:marnie],:hop_semis],
    [:hotel,:scene,:wyndon_hotel,[:hop_semis],:dinner_missing_leon],
    [:eric_chase1,:scene,:wyndon_city,[:hotel],:eric_chase1],
    [:eric_1,:trainer,:wyndon_city,[:eric_chase1],"eric1"],
    [:eric_chase2,:scene,:wyndon_city,[:eric_1],:eric_chase2],
    [:eric_2,:trainer,:wyndon_city,[:eric_chase2],"eric2"],
    [:eric_chase3,:scene,:wyndon_city,[:eric_2],:eric_chase3],
    [:eric_3,:trainer,:wyndon_city,[:eric_chase3],"eric3"],
    [:piers_station,:scene,:wyndon_station,[:eric_3],:key_and_piers],
    [:monorail,:scene,:wyndon_monorail,[:piers_station],:ride_to_tower],
    [:elijah,:trainer,:rose_reception,[:monorail],"elijah"],
    [:lift_1,:multi,:rose_lift,[:elijah],:lift_1],
    [:lift_2,:multi,:rose_lift,[:lift_1],:lift_2],
    [:lift_3,:multi,:rose_lift,[:lift_2],:lift_3],
    [:oleana,:trainer,:rose_roof,[:lift_3],"oleana"],
    [:rose_leon_scene,:scene,:rose_roof,[:oleana],:rose_leon],
    [:locker_finals,:scene,:wyndon_locker,[:rose_leon_scene],:finals_ready],
    [:bede,:trainer,:wyndon_arena,[:locker_finals],"bede_cup"],
    [:nessa,:trainer,:wyndon_arena,[:bede],"nessa_cup"],
    [:fourth_leader,:trainer,:wyndon_arena,[:nessa],:fourth_leader],
    [:raihan,:trainer,:wyndon_arena,[:fourth_leader],"raihan_cup"],
    [:hop_encourage,:scene,:wyndon_locker,[:raihan],:hop_encourages],
    [:broadcast,:scene,:wyndon_arena,[:hop_encourage],:darkest_day_broadcast],
    [:return_postwick,:scene,:postwick,[:broadcast],:meet_hop_return],
    [:relics,:scene,:weald_altar,[:return_postwick],:retrieve_both_relics],
    [:plant_arrive,:scene,:plant_arrival,[:relics],:oleana_requests_help],
    [:rose,:trainer,:plant_platform,[:plant_arrive],"rose"],
    [:summit_leon,:scene,:summit,[:rose],:leon_cannot_capture],
    [:eternatus,:wild,:summit,[:summit_leon],"eternatus"],
    [:eternamax,:wild,:summit,[:eternatus],"eternamax"],
    # Blue-only optional first hero before Leon: not required by original story.
    [:early_choice,:choice,:summit,[:eternamax],:early_hero],
    [:early_capture,:wild,:summit,[:early_choice],:first_hero_capture],
    [:recovery,:scene,:wyndon_hotel,[:eternamax],:recovery_three_days],
    [:locker_champion,:scene,:wyndon_locker,[:recovery],:champion_ready],
    [:leon,:trainer,:wyndon_arena,[:locker_champion],:leon],
    [:local_title,:title,:wyndon_arena,[:leon],:galar_champion],
    [:mom_post,:scene,:player_house,[:local_title],:mom_postgame],
    [:charmander_gift,:gift,:hop_house,[:local_title],:CHARMANDER],
    [:hop_post,:trainer,:weald_altar,[:mom_post],:hop_post],
    [:sonia_book,:gift,:weald_altar,[:hop_post],:SONIASBOOK],
    [:return_artifacts,:scene,:weald_altar,[:hop_post],:return_artifacts],
    [:brother_weald,:trainer,:weald_altar,[:return_artifacts],:brother_weald],
    [:sonia_scan,:scene,:lab,[:brother_weald],:sonia_scans],
    [:turffield_raid,:wild,:turffield_stadium,[:sonia_scan],"raid_turffield"],
    [:hulbury_raid,:wild,:hulbury_stadium,[:turffield_raid],"raid_hulbury"],
    [:motostoke_raid,:wild,:motostoke_stadium,[:turffield_raid],"raid_motostoke"],
    [:lab_brothers,:multi,:lab,[:hulbury_raid,:motostoke_raid],:lab_brothers],
    [:lab_spy,:scene,:lab,[:lab_brothers],:assistant_wishing_stars],
    [:stow_raid,:wild,:stow_stadium,[:lab_spy],:stow_raid],
    [:ballonlea_bede,:trainer,:ballonlea_stadium,[:lab_spy],"bede_post"],
    [:circhester_raid,:wild,:circhester_stadium,[:lab_spy],:circhester_raid],
    [:hammerlocke_raid,:wild,:hammerlocke_stadium,[:lab_spy],"raid_hammerlocke"],
    [:post_plant_unlock,:scene,:plant_arrival,[:stow_raid,:ballonlea_bede,:circhester_raid,:hammerlocke_raid],:yamper_unlock],
    [:brother_plant,:trainer,:plant_platform,[:post_plant_unlock],:brother_plant],
    [:angry_hero,:wild,:summit,[:brother_plant],:angry_hero],
    [:hero_rescue,:scene,:summit,[:angry_hero],:hero_rescues_hop],
    [:primary_capture,:wild,:summit,[:hero_rescue],:first_hero_capture],
    [:apologies,:scene,:summit,[:primary_capture],:brothers_atone],
    [:hop_catches_hero,:scene,:weald_altar,[:apologies],:hop_catches_opposite],
    [:hop_final,:trainer,:weald_altar,[:hop_catches_hero],:hop_final],
    [:story_end,:scene,:weald_altar,[:hop_final],:hop_professor_apology],
    # Blue adaptation only: one new encounter, not the Hop individual.
    [:second_capture,:wild,:summit,[:story_end],:second_hero_capture],
    [:battle_tower_reopen,:scene,:rose_reception,[:local_title],:battle_tower_reopen],
    [:type_null_gift,:gift,:rose_reception,[:battle_tower_reopen],:TYPENULL],
    [:rare_milo,:gift,:turffield_stadium,[:turffield_raid],:RARELEAGUECARD_MILO],
    [:rare_nessa,:gift,:hulbury_stadium,[:hulbury_raid],:RARELEAGUECARD_NESSA],
    [:rare_kabu,:gift,:motostoke_stadium,[:motostoke_raid],:RARELEAGUECARD_KABU],
    [:rare_stow,:gift,:stow_stadium,[:stow_raid],:RARELEAGUECARD_STOW],
    [:rare_bede,:gift,:ballonlea_stadium,[:ballonlea_bede],:RARELEAGUECARD_BEDE],
    [:rare_opal,:gift,:ballonlea_stadium,[:ballonlea_bede],:RARELEAGUECARD_OPAL],
    [:rare_circhester,:gift,:circhester_stadium,[:circhester_raid],:RARELEAGUECARD_CIRCHESTER],
    [:rare_raihan,:gift,:hammerlocke_stadium,[:hammerlocke_raid],:RARELEAGUECARD_RAIHAN]
  ].each{ |row| row[3].freeze; row.freeze }.freeze
  INDEX=ACTIONS.to_h{|row| [row[0],row]}.freeze
  POST_TITLE=ACTIONS.drop_while{|row|row[0]!=:mom_post}.map(&:first).freeze
  # Optional original-equivalent gifts use native receipt, never claim from an old
  # bag count. League cards are semantic tokens; map to a real item only if defined.
  CAPTURE_EVENTS=[:early_capture,:primary_capture,:second_capture].freeze
  ROLES=ACTIONS.map{|r|r[2]}.uniq.freeze
  FIXED_ROLES={route10:7020,wyndon_city:7010,postwick:7000,player_house:7021,hop_house:7100,lab:7024,weald_altar:7022}.freeze
  # No aliasing distinct native rooms; stage-specific actor IDs may share a map.

  class Controller
    def initialize(host,catalog,allow_early_hero:false)
      @host=host
      @catalog=catalog
      @early=allow_early_hero==true
      raise ArgumentError,"invalid catalog" unless catalog.is_a?(Hash) && catalog["schema"]==1 &&
        catalog["trainers"].is_a?(Hash) && catalog["wild"].is_a?(Hash)
      @busy=false
    end
    attr_reader :host
    def state(create=false)
      return nil unless host.region_key=="GALAR" && host.eighth_badge? && host.owner_id.is_a?(Integer)
      value=host.saved_state
      if value.nil? && create
        edition=host.gym_edition; starter=host.chosen_starter
        return nil unless EDITIONS.include?(edition) && STARTERS.include?(starter)
        value={schema:SCHEMA,owner:host.owner_id,edition:edition,starter:starter,done:{},receipts:{},captures:{},pair_choice:nil,capture_quarantine:{}}
        host.save_state(value)
      end
      return nil unless value.is_a?(Hash) && value[:schema]==SCHEMA && value[:owner]==host.owner_id &&
        EDITIONS.include?(value[:edition]) && STARTERS.include?(value[:starter]) &&
        value[:edition]==host.gym_edition && value[:starter]==host.chosen_starter &&
        value[:done].is_a?(Hash) && value[:receipts].is_a?(Hash) && value[:captures].is_a?(Hash) &&
        (value[:capture_quarantine].nil? || value[:capture_quarantine].is_a?(Hash)) &&
        (value[:pair_choice].nil? || HEROES.include?(value[:pair_choice]))
      value
    end
    def done?(key,s=state(false))
      !!(s && s[:done][key]==true && s[:receipts][key].is_a?(Hash))
    end
    def allowed?(key,s=state(false))
      key=key.to_sym
      row=INDEX[key]
      return false unless row && s && !done?(key,s) && row[3].all?{|p|done?(p,s)}
      return false if [:early_choice,:early_capture].include?(key) && (!@early || done?(:local_title,s))
      return false if key==:second_capture && !first_capture(s)
      return false if POST_TITLE.include?(key) && !(done?(:local_title,s) && host.local_title?)
      return false if key==:recovery && !s[:captures]["ETERNATUS"]
      return false if key==:local_title && !done?(:leon,s)
      true
    end
    def first_hero(s)
      s[:pair_choice] || (s[:edition]=="sword" ? "ZACIAN" : "ZAMAZENTA")
    end
    def other_hero(s)
      HEROES.find{|p|p!=first_hero(s)}
    end
    def first_capture(s)
      s[:captures][first_hero(s)]
    end
    def select_key(value,s)
      case value
      when :hop_semis then "hop_semi_#{s[:starter].downcase}"
      when :hop_post then "hop_post_#{s[:starter].downcase}"
      when :hop_final then "hop_final_#{s[:starter].downcase}_#{other_hero(s).downcase}"
      when :leon then "leon_#{s[:starter].downcase}"
      when :fourth_leader then s[:edition]=="sword" ? "bea_cup" : "allister_cup"
      when :brother_weald then "brother_weald_#{s[:edition]}"
      when :brother_plant then "brother_plant_#{s[:edition]}"
      when :stow_raid then "raid_stow_#{s[:edition]}"
      when :circhester_raid then "raid_circhester_#{s[:edition]}"
      when :angry_hero then "anger_#{other_hero(s).downcase}"
      when :first_hero_capture then "capture_#{first_hero(s).downcase}"
      when :second_hero_capture then "capture_#{other_hero(s).downcase}"
      else value.to_s
      end
    end
    def multi_spec(value,s)
      pairs={lift_1:%w[lift_jane lift_mateo],lift_2:%w[lift_kevin lift_carla],lift_3:%w[lift_adalyn lift_justin],
             lab_brothers:%w[brother_lab_sword brother_lab_shield]}
      keys=pairs[value]
      return nil unless keys
      partner="hop_lift_#{s[:starter].downcase}"
      # In lab Hop's original postgame party is required, not the tower's Lv49 team.
      partner="hop_post_#{s[:starter].downcase}" if value==:lab_brothers
      foes=keys.map{|k| @catalog["trainers"][k]}
      return nil unless foes.all? && @catalog["trainers"][partner]
      {"mode"=>"multi","enemy_keys"=>keys,"enemies"=>foes,"partner_key"=>partner,
       "partner"=>@catalog["trainers"][partner],"dmax"=>"none"}
    end
    def spec(row,s)
      _,kind,_,_,v=row
      case kind
      when :trainer
        id=select_key(v,s)
        data=@catalog["trainers"][id]
        data && {"id"=>id,"trainer"=>data}
      when :wild
        id=select_key(v,s)
        data=@catalog["wild"][id]
        data && {"id"=>id,"wild"=>data}
      when :multi
        multi_spec(v,s)
      else {"id"=>v.to_s}
      end
    end
    def action(key,interpreter)
      return :busy if @busy
      key=key.to_sym
      row=INDEX[key];return :unknown unless row
      # Authenticate live contact before creating even a new progress state.
      return :wrong_contact unless host.contact?(key,row[2],interpreter)
      s=state(true)
      return :unavailable unless s
      return :already_done if done?(key,s)
      return :locked unless allowed?(key,s)
      _,kind,role,_,_=row
      data=spec(row,s);return :missing_spec unless data
      @busy=true
      token=Object.new
      begin
        if kind==:choice
          selected=host.choose_hero
          return :cancelled unless HEROES.include?(selected)
          # This is an explicit player choice; native contact and eligibility checked above.
          s[:pair_choice]=selected
          record!(s,key,{kind:"choice",choice:selected})
          return :advanced
        end
        if key==:primary_capture && first_capture(s)
          # Only the explicitly authorized early capture may satisfy this route.
          # No second entity is invented and no additional grant occurs.
          return :locked unless done?(:early_capture,s)
          record!(s,key,{kind:"existing_early_capture",capture:first_capture(s).dup})
          return :advanced
        end
        before=nil
        if kind==:wild && data["wild"]["capture"]
          before=host.owned_snapshot
          return :storage_unverified unless before.is_a?(Hash)
          return :already_captured if s[:captures][data["wild"]["pokemon"]["species"]]
          return :capture_quarantined if (s[:capture_quarantine]||{})[data["wild"]["pokemon"]["species"]]
          return :storage_full unless host.capture_space?
        end
        receipt=host.perform(kind,key,role,data,token)
        verified=verified_receipt?(receipt,token,key,kind,role,s,data)
        if before
          after=host.owned_snapshot
          cap=verified ? verify_new_capture(before,after,data["wild"],receipt) : nil
          unless cap
            # A real stored individual may exist even if the battle witness is
            # incomplete. Do not delete it or grant a second one. Quarantine this
            # species for a native audit; no quest flag was awarded.
            if after.is_a?(Hash)
              new_ids=(after.keys-before.keys).select{|id| after[id].is_a?(Hash) && after[id][:owner]==host.owner_id &&
                after[id][:species]==data["wild"]["pokemon"]["species"]}
              if !new_ids.empty?
                s[:capture_quarantine]||={}
                s[:capture_quarantine][data["wild"]["pokemon"]["species"]]={action:key,identities:new_ids}
                host.save_state(s)
                return :capture_quarantined
              end
            end
            return verified ? :capture_not_verified : :failed
          end
          species=data["wild"]["pokemon"]["species"]
          return :duplicate_capture if s[:captures].values.any?{|old|old[:identity]==cap[:identity]}
          s[:captures][species]=cap
        else
          return :failed unless verified
          return :title_not_verified if kind==:title && !host.local_title?
        end
        record!(s,key,portable_receipt(receipt))
        :advanced
      ensure
        @busy=false
        host.clear_transients
      end
    end
    def verified_receipt?(r,token,key,kind,role,s,data)
      return false unless r.is_a?(Hash) && r[:token].equal?(token) && r[:action]==key &&
        r[:kind]==kind && r[:role]==role && r[:owner]==s[:owner] && r[:native]==true
      result=r[:result]
      case kind
      when :trainer
        result==:win && r[:decision]==1 && r[:team_key]==data["id"] &&
          r[:enemy_names]==[data["trainer"]["name"]]
      when :multi
        result==:win && r[:decision]==1 && r[:team_keys]==data["enemy_keys"] &&
          r[:partner_key]==data["partner_key"] && r[:sides]==[2,2]
      when :wild
        d=data["wild"]
        return false unless r[:encounter_key]==data["id"] &&
          r[:species]==d["pokemon"]["species"] && r[:opponent_form]==d["pokemon"].fetch("form",0)
        if d["kind"]=="story_raid_capture"
          return false unless r[:raid_victory]==true && r[:allies]==%w[HOP ZACIAN ZAMAZENTA] &&
            r[:scripted_turns]==3 && r[:decision]==4 && result==:capture &&
            actual_raid_allies?(r,3)
        elsif d["kind"].start_with?("forced_dynamax_")
          return false unless r[:dynamax]==true && r[:decision]==1 && result==:win
          return false if d["kind"].end_with?("_raid") && (r[:allies]!=d["allies"] || !actual_raid_allies?(r,3))
        elsif d["capture"]
          return false unless result==:capture && r[:decision]==4
        else
          return false unless result==:win && r[:decision]==1
        end
        return false if !d["capture"] && r[:captured_identity]
        true
      when :scene
        result==:completed && r[:scene_key]==data["id"] && r[:completed_scene]==true &&
          (key!=:enter_wyndon || r[:arrival_role]==:wyndon_city) &&
          (key!=:monorail || r[:arrival_role]==:rose_reception) &&
          (key!=:relics || r[:relics]==%w[RUSTEDSWORD RUSTEDSHIELD])
      when :gift
        result==:received && r[:gift_key]==data["id"] && r[:granted_delta]==1
      when :title
        result==:awarded && r[:title_region]=="GALAR" && r[:title_key]==data["id"]
      else false
      end
    end
    def actual_raid_allies?(r,count)
      a=r[:allies_active_verified]
      r[:raid_layout]=="3v1_rotation" && a.is_a?(Array) && a.length==count && a.all?{|v| v.is_a?(Integer)&&v>0} && a.uniq.length==count
    end
    def verify_new_capture(before,after,d,r)
      return nil unless after.is_a?(Hash)
      identity=r[:captured_identity]
      return nil if identity.nil? || before.key?(identity) || !after.key?(identity)
      pk=after[identity]
      return nil unless pk.is_a?(Hash) && pk[:owner]==host.owner_id &&
        pk[:species]==d["pokemon"]["species"] && pk[:form]==d["catch_form"]
      # Check that the witness corresponds to the actual new stored individual,
      # not merely a boolean returned by battle or a Pokédex seen flag.
      {identity:identity,owner:pk[:owner],species:pk[:species],form:pk[:form],map:host.contact_map_id}
    end
    def portable_receipt(receipt)
      receipt.reject{|k,_|k==:token}.transform_values{|v| primitive_copy(v)}
    end
    def primitive_copy(value)
      case value
      when Array then value.map{|v|primitive_copy(v)}
      when Hash then value.to_h{|k,v|[primitive_copy(k),primitive_copy(v)]}
      when String then value.dup
      when NilClass,TrueClass,FalseClass,Integer,Symbol then value
      else raise TypeError,"nonportable receipt #{value.class}"
      end
    end
    def record!(s,key,r)
      s[:receipts][key]=r
      s[:done][key]=true
      host.save_state(s)
    end
    def complete?(key)
      done?(key,state(false))
    end
    def gate_allowed?(gate)
      return false unless host.region_key=="GALAR" && host.eighth_badge?
      s=state(false)
      if s && done?(:local_title,s)
        return done?(:post_plant_unlock,s) if [:plant_arrival,:plant_platform,:post_plant].include?(gate)
        return done?(:brother_plant,s) if [:summit,:post_summit].include?(gate)
      end
      return true if [:rail_hammerlocke_white_hill,:white_hill_route10,:route10_wyndon].include?(gate)
      if gate==:wyndon_arena_by_stage
        return [:locker_semis,:locker_finals,:locker_champion].any?{|v|done?(v,s)}
      end
      required={wyndon_lobby: :enter_wyndon,wyndon_locker: :register,wyndon_semis: :locker_semis,
        wyndon_hotel: :hop_semis,wyndon_station: :eric_3,monorail: :piers_station,
        rose_reception: :monorail,rose_lift: :elijah,rose_roof: :lift_3,
        wyndon_finals: :locker_finals,plant_arrival: :relics,plant_platform: :plant_arrive,
        summit: :rose,wyndon_champion: :locker_champion,post_plant: :post_plant_unlock,
        post_summit: :brother_plant,second_hero: :story_end}
      key=required[gate];key && done?(key,s) ? true : false
    end
    def progress
      s=state(false)
      return {} unless s
      {completed:ACTIONS.count{|a|done?(a[0],s)},total:ACTIONS.length,
       title:done?(:local_title,s)&&host.local_title?,captures:s[:captures].keys.sort,quarantined:(s[:capture_quarantine]||{}).keys.sort,
       story:done?(:story_end,s),next_actions:ACTIONS.map(&:first).select{|k|allowed?(k,s)}}
    end
  end

  # Live host for the integration layer. The native runners are explicit: no
  # speculative replacement of scripted raid with ordinary wild fight is used.
  # Runners receive the ONLY transient token that can advance this invocation.
  # A runner must issue a receipt from a native battle end / real transfer /
  # actual inventory delta. Merely returning true or a forged decision is rejected.
  class EngineHost
    attr_reader :contact_map_id, :active_contact
    def initialize(contacts:,role_maps:,runners:,eighth_milestone:,champion_milestone:,gym_edition_proc:,starter_proc:)
      @contacts=contacts;@maps=role_maps;@runners=runners
      @eighth=eighth_milestone;@champion=champion_milestone
      @edition=gym_edition_proc;@starter=starter_proc
      raise ArgumentError,"native runner map" unless @runners.is_a?(Hash)
      raise ArgumentError,"role map" unless @maps.is_a?(Hash)
      raise ArgumentError,"occupied role" unless @maps.values.compact.all?{|n|n.is_a?(Integer) && n>0} &&
        @maps.values.compact.uniq==@maps.values.compact
      FIXED_ROLES.each{|k,id| raise "role identity mismatch #{k}" if @maps[k] && @maps[k]!=id}
      # Known registry IDs are not all valid assigned room IDs. Integration
      # must supply exact hashes/contact labels from the approved room assets.
      @contacts.each do |key,c|
        raise "unknown contact" unless INDEX.key?(key)
        role=INDEX[key][2]
        raise "contact not mapped" unless c.is_a?(Hash) && @maps[role] &&
          c[:map_id]==@maps[role] && c[:event_id].is_a?(Integer) && c[:event_id]>0 &&
          c[:xy].is_a?(Array) && c[:xy].length==2 && c[:label].is_a?(String) && !c[:label].empty? &&
          c[:body_sha256].is_a?(String) && c[:body_sha256].match?(/\A[0-9a-f]{64}\z/)
      end
    end
    def region_key
      return nil unless defined?(MapIDGalarFirstGym) && MapIDGalarFirstGym.context?
      "GALAR"
    end
    def owner_id;$player&.id;end
    def chosen_starter;@starter.call.to_s.upcase;end
    def gym_edition;@edition.call.to_s.downcase;end
    def milestones
      info=BlueRegions.info("GALAR")
      info.is_a?(Hash) ? Array(info["milestones"]) : []
    end
    def achievements
      reg=$PokemonGlobal&.blue_regions
      reg ? Array(BlueRegions.local_achievements(reg,"GALAR")) : []
    end
    def eighth_badge?
      region_key=="GALAR" && milestones.include?(@eighth) && achievements.include?(@eighth) &&
        @runners[:eight_badges] && @runners[:eight_badges].call==true
    end
    def local_title?
      region_key=="GALAR" && (@runners[:title_owned] ? @runners[:title_owned].call==true : milestones.include?(@champion) && achievements.include?(@champion))
    end
    def saved_state;$PokemonGlobal.instance_variable_get(STATE);end
    def save_state(s);$PokemonGlobal.instance_variable_set(STATE,s);end
    def contact?(key,role,i)
      c=@contacts[key];return false unless c && @maps[role] && $game_map && $game_temp &&
        $game_map.map_id==@maps[role] && !$game_temp.in_battle && !$game_temp.player_transferring
      # The room's actual deployed image/map receives the same independent source
      # signature registered by integration; don't trust map number alone.
      return false unless @runners[:body_digest] && @runners[:body_digest].call(role)==c[:body_sha256]
      if c[:mode]==:touch
        e=$game_map.events[c[:event_id]]
        # Signed map body, authentic interpreter event identity, exact tile.
        return false unless i && i.equal?(pbMapInterpreter) && i.instance_variable_get(:@event_id)==c[:event_id] &&
          e && e.name==c[:label] && [e.x,e.y]==c[:xy] &&
          ([$game_player.x,$game_player.y]==c[:xy] || ([$game_player.x,$game_player.y]==c[:stand] &&
            MapIDGalarFirstGym.contact(i,c[:map_id],c[:event_id],c[:xy],c[:label])))
      else
        return false unless MapIDGalarFirstGym.contact(i,c[:map_id],c[:event_id],c[:xy],c[:label])
      end
      @active_contact=c
      @contact_map_id=c[:map_id]
      true
    end
    def choose_hero
      answer=pbMessage("Qual dos heróis deseja encontrar primeiro?",["Zacian","Zamazenta","Cancelar"],3)
      ["ZACIAN","ZAMAZENTA"][answer] if answer.is_a?(Integer) && [0,1].include?(answer)
    end
    def native_owned_record(pk)
      return nil unless pk && pk.respond_to?(:personalID) && pk.respond_to?(:owner) && pk.owner &&
        pk.respond_to?(:species) && pk.respond_to?(:form)
      # Store basic native identity only; no whole objects, no private trainer data.
      identity="#{pk.owner.id}:#{pk.personalID}"
      [identity,{owner:pk.owner.id,species:pk.species.to_s,form:pk.form}]
    end
    def owned_snapshot
      st=$PokemonStorage
      return nil unless $player && st && st.respond_to?(:maxBoxes) && st.respond_to?(:maxPokemon)
      out={}
      collect=lambda do |pk|
        return if pk.nil?
        row=native_owned_record(pk);raise "identity unavailable" unless row
        raise "duplicate identity" if out.key?(row[0])
        out[row[0]]=row[1]
      end
      $player.party.each{|pk|collect.call(pk)}
      st.maxBoxes.times{|box| st.maxPokemon(box).times{|slot|collect.call(st[box,slot])}}
      out
    rescue StandardError
      nil
    end
    def capture_space?
      return false unless $player && $PokemonStorage
      return true if $player.party.length<6
      st=$PokemonStorage
      st.maxBoxes.times{|b|return true if (0...st.maxPokemon(b)).any?{|i|st[b,i].nil?}}
      false
    rescue StandardError
      false
    end
    def perform(kind,key,role,data,token)
      callback=@runners[kind]
      return nil unless callback
      callback.call(key,role,data,token,self)
    end
    def clear_transients
      @active_contact=nil
      callback=@runners[:cleanup]
      callback.call if callback
    end
  end

  # Explicit call by integration. Do not autoload from Scripts/Plugins.
  def self.load_catalog(path)
    JSON.parse(File.read(path,encoding:"UTF-8"))
  end
  def self.configure!(host,catalog,allow_early_hero:false)
    @controller=Controller.new(host,catalog,allow_early_hero:allow_early_hero)
  end
  def self.interact(interpreter,key)
    @controller ? @controller.action(key,interpreter) : :unconfigured
  end
  def self.progress;@controller ? @controller.progress : {};end
  def self.complete?(key);@controller ? @controller.complete?(key.to_sym) : false;end
  def self.gate_allowed?(key);@controller ? @controller.gate_allowed?(key.to_sym) : false;end
end
