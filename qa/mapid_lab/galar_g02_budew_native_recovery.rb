# Hosted candidate: actual passenger choices, paired railway transfer and
# off-station dry Meetup walk. Do not force UI results or save to advance.
module BlueGalarG02NativeRail
  SLOTS={city:[7001,56,47],wedgehurst_hall:[7023,27,17],
         wild_hall:[7099,29,17],meetup:[7038,24,20],rolling:[7039,92,49],
         east:[7042,58,66],motostoke:[7002,72,62],motostoke_center:[7100,28,17],motostoke_lobby:[7101,26,18],motostoke_hotel:[7102,27,21]}.freeze
  EVENTS={town_entry:7300,town_exit:7301,ride_out:7302,ride_back:7303,
          trail_exit:7304,trail_entry:7305,meetup_to_rolling:7310,rolling_to_meetup:7311,
          rolling_to_east:7312,east_to_rolling:7313,east_to_motostoke:7314,motostoke_to_east:7315,
          city_center:7320,center_city:7321,city_lobby:7322,lobby_city:7323,city_hotel:7330,hotel_city:7331}.freeze

  CITY_ACTORS={
    center_sonia: [:motostoke_center,7324,[14,9],[14,10],8,"trainer_BLUE_GALAR_SONIA_QA"],
    lower_leon: [:motostoke,7325,[55,21],[55,22],8,"NPC_SWSH_Leon"],
    lobby_registrar: [:motostoke_lobby,7327,[18,6],[18,7],8,"BlueGalarMotostokeClerkQA"]
  }.freeze

  HOTEL_ACTORS={
    lore:[7332,[12,11],[12,12],8,"trainer_BLUE_GALAR_SONIA_QA"],
    yell_a:[7333,[10,13],[10,14],8,"BlueGalarYellAQA"],
    yell_b:[7334,[16,13],[16,14],8,"BlueGalarYellBQA"],
    yell_multi:[7335,[13,13],[13,14],8,"BlueGalarYellAQA"],
    marnie:[7336,[15,12],[15,13],8,"BlueGalarMarnieQA"],
    desk:[7337,[13,4],[13,5],8,"BlueGalarMotostokeClerkQA"]
  }.freeze

  def self.hotel_contact(k,i,pin)
    id_,at,stand,face,graphic=HOTEL_ACTORS.fetch(k)
    return false unless pin==ENV.fetch("BLUE_GALAR_G02_MOTO_COHORT") &&
      attest($game_map,:motostoke_hotel,@maps.fetch(:motostoke_hotel)[:sha256]) &&
      [$game_player.x,$game_player.y,$game_player.direction]==[*stand,face]
    e=$game_map.events[id_]
    e && e.name=="GALAR_BUDEW_#{k.to_s.upcase}" && [e.x,e.y]==at && e.character_name==graphic &&
      e.equal?(i.get_self) && e.list.equal?(i.instance_variable_get(:@list))
  end

  def self.city_contact(k,i,pin)
    role,eid,at,stand,face,sprite=CITY_ACTORS.fetch(k)
    return false unless pin==ENV.fetch("BLUE_GALAR_G02_MOTO_COHORT") &&
      attest($game_map,role,@maps.fetch(role)[:sha256]) && [$game_player.x,$game_player.y,$game_player.direction]==[*stand,face]
    e=$game_map.events[eid]
    e && e.name==(k==:lower_leon ? "GALAR_MOTOSTOKE_LIFT_ASCENT" : "GALAR_MOTOSTOKE_#{k.to_s.upcase}") &&
      [e.x,e.y]==at && e.character_name==sprite && e.equal?(i.get_self) && e.list.equal?(i.instance_variable_get(:@list))
  end

  def self.forecourt_released?
    $game_self_switches && $PokemonGlobal &&
      $game_self_switches[[7001,BlueGalarG01R::STATION[:id],"A"]]==true && BlueGalarG02NativeStory.stage==:band_ready
  end

  def self.stock_band?
    BlueGalarG02NativeStory.stage==:band_ready &&
     $bag && $bag.quantity(:BLUE_GALAR_DYNAMAXBAND)==1 &&
     $bag.quantity(:BLUE_GALAR_ENDORSEMENT)==1 && $bag.quantity(:BLUE_GALAR_WISHINGSTAR)==0
  end

  def self.setup(profile)
    raise "rail instrumentation requires the owned hosted cold slot" unless
      ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("BLUE_GALAR_L_MODE")=="weald_continue" &&
      BlueGalarG01W.writes.empty? && !@maps && $player.save_slot=="File A"
    s=BlueGalarG02NativeSonia.blob(File.join(profile,"g02-rail-map.tsv"),ENV.fetch("BLUE_GALAR_G02_RAIL_FILE"))
    entries=s.lines.map do |line|
      a=line.strip.split("\t")
      raise "bad exact railway row" unless a.length==5 && a[1,3].all?{|v|v.match?(/\A\d{1,4}\z/)} &&
        a[4].match?(/\A[0-9a-f]{64}\z/)
      name=a.first.to_sym
      mid,w,h=a[1,3].map(&:to_i)
      raise "wrong railway hall identity" unless SLOTS.fetch(name)==[mid,w,h]
      [name,{id:mid,size:[w,h],sha256:a[4]}]
    end
    @maps=entries.to_h
    raise "missing exact approved trail roles" unless entries.size==SLOTS.size && @maps.keys.sort==SLOTS.keys.sort
    @decoded={}
    @maps.each do |role,expect|
      next if role==:city
      raw=BlueGalarG02NativeSonia.blob("Data/Map#{expect[:id]}.rxdata",expect[:sha256])
      @decoded[role]=BlueGalarG02NativeSonia.tree(Marshal.load(raw))
    end
    @rail=BlueGalarFirstRailJourney.configure!(revision:ENV.fetch("BLUE_GALAR_G02_RAIL_SEAL"),
      maps:@maps,actions:EVENTS,attest_map:method(:attest).to_proc,
      same_starter:proc{|meta|meta.equal?($PokemonGlobal) && BlueGalarApprovedOpening.starter_receipt},
      legitimate_band:proc{|meta|meta.equal?($PokemonGlobal) && stock_band?})
    raise "could not install exact native railway observer" unless BlueGalarFirstRailJourney.install_observer!
    BlueGalarMeetupBoxLink.install!(revision:@maps.fetch(:meetup)[:sha256],
      attest:method(:attest).to_proc,
      owner:proc{|meta|meta.equal?($PokemonGlobal) && BlueGalarApprovedOpening.starter_receipt},
      rail:proc{|meta|meta.equal?($PokemonGlobal) && meta.instance_variable_get(BlueGalarFirstRailJourney::KEY)})
    moto=ENV.fetch("BLUE_GALAR_G02_MOTO_COHORT")
    BlueGalarMotostokeFirstVisit.activate!(revision:moto,contact:method(:city_contact).to_proc,
      starter:proc{|meta|meta.equal?($PokemonGlobal) && BlueGalarApprovedOpening.starter_receipt},
      reached_city:proc{|meta|meta.equal?($PokemonGlobal) && @rail.land_visits.include?(:east_to_motostoke)},
      reached_upper:proc{|meta|r=meta.instance_variable_get(BlueGalarMotostokeLift::KEY); meta.equal?($PokemonGlobal) && r &&
        r[:owner]==$player.id && r[:ascended]==r[:descended]+1},
      valid_endorsement:proc{|meta|meta.equal?($PokemonGlobal) && stock_band?})
    BlueGalarMotostokeLift.configure!(revision:moto,actions:{ascent:7325,descent:7326},
      witness:proc{|m,hash|attest(m,:motostoke,hash)},
      legitimate_starter:proc{|meta|meta.equal?($PokemonGlobal) && BlueGalarApprovedOpening.starter_receipt},
      visit_and_gift:proc{|meta|BlueGalarMotostokeFirstVisit.active.lift_entitled?(meta)})
    raise "could not install actual Motostoke lift transfer observer" unless BlueGalarMotostokeLift.observe!
    BlueGalarMotostokeLocalNurse.enable!(pin:moto,map_id:7100,event_id:7338,
      attest:proc{|m|attest(m,:motostoke_center,@maps.fetch(:motostoke_center)[:sha256])})
    BlueGalarBudewFirstNight.activate!(revision:moto,contact:method(:hotel_contact).to_proc,
      starter:proc{|meta|meta.equal?($PokemonGlobal) && BlueGalarApprovedOpening.starter_receipt},
      registration:proc{|meta|meta.equal?($PokemonGlobal) && BlueGalarMotostokeFirstVisit.active.jersey},
      at_hotel:proc{|meta|meta.equal?($PokemonGlobal) && @rail.motostoke_visits.include?(:city_hotel)})
    @rail
  end

  def self.attest(map,role,seal)
    m=@maps.fetch(role)
    return false unless m[:sha256]==seal
    return BlueGalarG02NativeSonia.attest(map,:town,seal) if role==:city
    local=map.instance_variable_get(:@map)
    return false unless local && BlueGalarG02NativeSonia.tree(local)==@decoded.fetch(role) &&
      BlueGalarG01Y.sha256(File.binread("Data/Map#{m[:id]}.rxdata"))==seal
    expected={}
    BlueGalarFirstRailJourney::CONTACT.each do |k,(src,_,xy,_,_,_)|
      sign=[:rolling_to_east,:east_to_rolling].include?(k) ? "BlueGalarWildAreaWaypostQA" : ""
      label=BlueGalarFirstRailJourney::CITY_DOORS.include?(k) ? "GALAR_FIRST_MOTOSTOKE_" : "GALAR_FIRST_RAIL_"
      expected[EVENTS.fetch(k)]=[xy,label+k.to_s.upcase,sign] if src==role
    end
    expected[7316]=[[13,10],"GALAR_FIRST_MEETUP_SONIA_BOX","trainer_BLUE_GALAR_SONIA_QA"] if role==:meetup
    CITY_ACTORS.each do |key,(loc,eid,at,_,_,sprite)|
      name=key==:lower_leon ? "GALAR_MOTOSTOKE_LIFT_ASCENT" : "GALAR_MOTOSTOKE_#{key.to_s.upcase}"
      expected[eid]=[at,name,sprite] if role==loc
    end
    expected[7326]=[[55,17],"GALAR_MOTOSTOKE_LIFT_DESCENT",""] if role==:motostoke
    HOTEL_ACTORS.each do |k,(id,at,_,_,sprite)|
      expected[id]=[at,"GALAR_BUDEW_"+k.to_s.upcase,sprite] if role==:motostoke_hotel
    end
    expected[7338]=[[14,6],"GALAR_MOTOSTOKE_LOCAL_NURSE","BlueGalarNurseQA"] if role==:motostoke_center
    return false unless map.events.keys.sort==expected.keys.sort
    expected.all? do |eid,(xy,name,graphic)|
      e=map.events.fetch(eid)
      e.map_id==m[:id] && [e.x,e.y]==xy && e.name==name && e.trigger==0 && e.character_name==graphic
    end
  end

  def self.prove_early_block
    e=$game_map.events.fetch(BlueGalarG01R::STATION[:id])
    raise "Rail gate/meeting page no longer closed during the first Wedgehurst visit" unless
      !stock_band? && !@rail.traveled? && !forecourt_released? &&
      [e.x,e.y]==[14,41] && e.character_name==BlueGalarG01R::LEON && !e.through
  end

  def self.release_forecourt
    raise "can clear station front only after the real Band checkpoint" unless
      stock_band? && !forecourt_released? && BlueGalarG01W.writes.empty? && $game_map.map_id==7001
    eid=BlueGalarG01R::STATION[:id]
    e=$game_map.events.fetch(eid)
    raise "wrong prior station actor" unless [e.x,e.y]==[14,41] &&
      e.character_name==BlueGalarG01R::LEON && !e.through
    $game_self_switches[[7001,eid,"A"]]=true
    e.refresh
    raise "native late page did not depart the station forecourt" unless forecourt_released? &&
      e.through && e.character_name.empty? && e.list.map(&:code)==[0]
  end

  def self.progress
    @rail && @rail.traveled?
  end

  def self.land_visits
    @rail.land_visits
  end
end

module BlueGalarG01LWindows
  def self.g02_rail_action(key,press=nil,blocked=false)
    roles=BlueGalarG02NativeRail::SLOTS
    data=BlueGalarFirstRailJourney::CONTACT
    src,dest,_,at,face,reverse=data.fetch(key)
    _,_,_,arrival,facing,_=data.fetch(reverse)
    q=BlueGalarG02Choice
    q.key=press
    q.used=false
    q.since=System.uptime
    g02_walk(*at)
    origin=[roles.fetch(src)[0],*at]
    target=blocked ? origin : [roles.fetch(dest)[0],*arrival]
    g02_native_action(BlueGalarG02NativeRail::EVENTS.fetch(key),origin,face,target)
    need(q.used,"rail native confirmation did not receive the requested key") if press
    need($game_player.direction==BlueGalarFirstRailJourney::OPPOSITE.fetch(facing),
         "stock railway arrival facing differs") unless blocked
  ensure
    q.key=nil if q
  end

  def self.g02_native_roundtrip_rail
    rail=BlueGalarG02NativeRail
    owner=$player
    rail.release_forecourt
    BlueGalarG01W.deadline=System.uptime+960
    f=$player.money
    keys=[:BLUE_GALAR_ENDORSEMENT,:BLUE_GALAR_WISHINGSTAR,:BLUE_GALAR_DYNAMAXBAND].map{|k|$bag.quantity(k)}
    g02_rail_action(:town_entry)
    need(native_colors>4 && !rail.progress,"first rail hall did not render or credited a travel early")
    g02_rail_action(:ride_out,Input::BACK,true)
    need(!rail.progress && $player.money==f,"cancelled train created a ticket or precedence")
    g02_rail_action(:ride_out,Input::USE)
    need(rail.progress && native_colors>4,"railway arrival did not enter correct second hall")
    g02_rail_action(:trail_exit)
    need(native_colors>4 && pos==[7038,13,12],"wrong actual Meetup Spot arrival")
    g02_walk(13,11)
    item=BlueGalarMeetupBoxLink::ITEM
    key=BlueGalarMeetupBoxLink::KEY
    need($bag.quantity(item)==0 && !$PokemonGlobal.instance_variable_defined?(key),
         "existing save item would hide the actual first Sonia gift")
    g02_native_action(7316,[7038,13,11],8,[7038,13,11])
    record=$PokemonGlobal.instance_variable_get(key)
    need(record && record[:owner]==$player.id && record[:status]==:received && $bag.quantity(item)==1,
         "real Sonia contact did not grant stock Box Link")
    g02_native_action(7316,[7038,13,11],8,[7038,13,11])
    need($bag.quantity(item)==1 && $PokemonGlobal.instance_variable_get(key).equal?(record),
         "repeat Sonia interaction duplicated key or changed receipt")
    @g02_meetup_box_native=true
    g02_walk(13,12)
    walk=g02_local_path([8,1])
    need(walk && walk.length==16,"native Meetup dry path differs from signed 16-step corridor")
    walk.each{|step|drive(step)}
    need($game_player.direction && !($game_player.passable?(8,1,8)), "north Meetup walk boundary opened without the authored Action")
    onward=[:meetup_to_rolling,:rolling_to_east,:east_to_motostoke]
    onward.each do |key|
      g02_rail_action(key)
      need(native_colors>4 && BlueGalarG02NativeRail.land_visits.last==key,
           "new dry map not actually rendered or exact arrival unattested")
    end
    qa_motostoke_visit_after_meetup
    g02_walk(55,22)
    g02_native_action(7325,[7002,55,22],8,[7002,55,16])
    need($player.money==f,"first train/City changed funds before any Hotel battle")
    hotel_balance=qa_budew_native_match_after_registration
    need(hotel_balance==[$player.money-f,$player.money],"Hotel settlement did not match the signed battle-only ledger")
    g02_walk(55,16)
    g02_native_action(7326,[7002,55,16],2,[7002,55,22])
    home=[:motostoke_to_east,:east_to_rolling,:rolling_to_meetup]
    home.each { |key| g02_rail_action(key) }
    need(BlueGalarG02NativeRail.land_visits==onward+home &&
         pos==[7038,8,1],"unverified reverse Wild Area transfer or wrong hub")
    g02_rail_action(:trail_entry)
    g02_rail_action(:ride_back,Input::USE)
    g02_rail_action(:town_exit)
    r=$PokemonGlobal.instance_variable_get(BlueGalarFirstRailJourney::KEY)
    need(r && r.values_at(:out,:back)==[1,1] && pos==[7001,14,41] && $player.equal?(owner) &&
         f+hotel_balance[0]==$player.money && hotel_balance[1]==$player.money && BlueGalarG01W.writes.empty? &&
         keys==[:BLUE_GALAR_ENDORSEMENT,:BLUE_GALAR_WISHINGSTAR,:BLUE_GALAR_DYNAMAXBAND].map{|k|$bag.quantity(k)},
         "rail roundtrip changed story items, money, owner or save")
    @g02_first_rail_native=true
    BlueGalarG01R.checkpoint("g02-native-box-link-once-and-six-dry-wayposts-with-lower-motostoke-no-lift")
  end
end

# Only activated in the exact disposable Windows QA Continue process.
module BlueGalarMotostokeNativeInputs
  class << self
    attr_accessor :number_key,:confirm_key,:number_used,:confirm_used,:since,:confirm_since
  end
  module Tap
    def update(*args)
      ctx=BlueGalarMotostokeNativeInputs
      if ctx.number_key && System.uptime-ctx.since>14
        raise "native jersey UI stalled: number=#{ctx.number_used} confirmation=#{ctx.confirm_used} prompt=#{!ctx.confirm_since.nil?}"
      end
      super
    end

    def trigger?(key,*args)
      ctx=BlueGalarMotostokeNativeInputs
      if ctx.number_key
        label=caller_locations(1,14).find{|frame|frame.base_label!="trigger?"}&.base_label
        if label=="pbChooseNumber"
          if key==ctx.number_key && !ctx.number_used && System.uptime-ctx.since>=0.35
            ctx.number_used=true
            return true
          end
          return false if [Input::USE,Input::BACK].include?(key)
        elsif ctx.confirm_key && label=="pbShowCommands"
          # pbConfirmMessage also displays its text before opening the
          # choice window. Never consume the confirmation key there.
          ctx.confirm_since ||= System.uptime
          if key==ctx.confirm_key && ctx.number_used && !ctx.confirm_used &&
              System.uptime-ctx.confirm_since>=0.25
            ctx.confirm_used=true
            return true
          end
          return false if [Input::USE,Input::BACK].include?(key)
        end
      end
      super
    end
  end
end

module BlueGalarG01LWindows
  def self.qa_motostoke_jersey(key,choice=nil)
    ctx=BlueGalarMotostokeNativeInputs
    g02_walk(18,7)
    ctx.number_key,ctx.confirm_key=key,choice
    ctx.number_used,ctx.confirm_used=false,false
    ctx.confirm_since=nil
    ctx.since=System.uptime
    g02_native_action(7327,[7101,18,7],8,[7101,18,7])
    need(ctx.number_used && (!choice || ctx.confirm_used),"verified native Motostoke number/confirmation view was not used")
  ensure
    ctx.number_key,ctx.confirm_key=nil,nil if ctx
  end

  def self.qa_motostoke_visit_after_meetup
    need(pos==[7002,55,60],"not the authentic same-owner lower Motostoke arrival")
    who=$player
    stage=BlueGalarMotostokeFirstVisit.active
    band=[$bag.quantity(:BLUE_GALAR_ENDORSEMENT),$bag.quantity(:BLUE_GALAR_DYNAMAXBAND)]
    card=:BLUE_GALAR_LEON_LEAGUE_CARD
    lift_key=BlueGalarMotostokeLift::KEY
    gift=BlueGalarMotostokeFirstVisit::STARTER_GIFT.fetch(BlueGalarApprovedOpening.starter_receipt.fetch(:species))
    gift_before=$bag.quantity(gift)
    need(!stage.lift_entitled?($PokemonGlobal) && $bag.quantity(card)==0 &&
         !$PokemonGlobal.instance_variable_defined?(lift_key),"start already rewarded in Motostoke")
    # A legitimate Action on Leon's footprint before the Center is denied;
    # no teleport to the upper tier and no starter item.
    g02_walk(55,22)
    g02_native_action(7325,[7002,55,22],8,[7002,55,22])
    need($bag.quantity(gift)==gift_before && !$game_player.passable?(55,22,8),"early lift or gift bypassed")
    g02_rail_action(:city_center)
    g02_walk(14,10)
    g02_native_action(7324,[7100,14,10],8,[7100,14,10])
    need(native_colors>4 && $bag.quantity(card)==1 && !stage.lift_entitled?($PokemonGlobal),"Sonia visit did not give native League Card")
    g02_native_action(7324,[7100,14,10],8,[7100,14,10])
    need($bag.quantity(card)==1,"repeat Sonia contact duplicated the League Card")
    g02_walk(14,7)
    qa_budew_answer(Input::USE){g02_native_action(7338,[7100,14,7],8,[7100,14,7])}
    m=$PokemonGlobal
    need([m.pokecenterMapId,m.pokecenterX,m.pokecenterY,m.pokecenterDirection]==[7100,14,7,8],
         "native local health checkpoint was not created by the nurse")
    g02_rail_action(:center_city)
    g02_walk(55,22)
    g02_native_action(7325,[7002,55,22],8,[7002,55,22])
    need($bag.quantity(gift)==gift_before+1 && stage.lift_entitled?($PokemonGlobal),
         "real Leon contact did not give the correct starter-held item once")
    g02_native_action(7325,[7002,55,22],8,[7002,55,16])
    record=$PokemonGlobal.instance_variable_get(lift_key)
    need(record && record.values_at(:ascended,:descended)==[1,0] &&
         !$game_player.passable?(55,16,2),"native same-map lift ascent not witnessed or ledge walk opened")
    g02_rail_action(:city_lobby)
    need(native_colors>4 && stage.jersey.nil?,"authenticated lobby or initially unregistered state missing")
    Input.singleton_class.prepend(BlueGalarMotostokeNativeInputs::Tap)
    qa_motostoke_jersey(Input::BACK)
    need(stage.jersey.nil?,"canceled number selection awarded registration")
    qa_motostoke_jersey(Input::USE,Input::USE)
    need(stage.jersey=="000" && band==[$bag.quantity(:BLUE_GALAR_ENDORSEMENT),$bag.quantity(:BLUE_GALAR_DYNAMAXBAND)],
         "native chosen jersey or preserved credential differs")
    g02_native_action(7327,[7101,18,7],8,[7101,18,7])
    need(stage.jersey=="000","repeated registration altered the stored number")
    g02_rail_action(:lobby_city)
    g02_walk(55,16)
    g02_native_action(7326,[7002,55,16],2,[7002,55,22])
    record=$PokemonGlobal.instance_variable_get(lift_key)
    need(record && record.values_at(:ascended,:descended)==[1,1] && $player.equal?(who) &&
      $bag.quantity(card)==1 && $bag.quantity(gift)==gift_before+1 && stage.jersey=="000" && BlueGalarG01W.writes.empty?,
      "Motostoke city/cold save/campaign rewards changed after physical built-in lift return")
    @g02_motostoke_visit_native=true
  end
end

# QA only: drive real stock fight/target input. Do not assign indexes,
# select outcomes, change party stats, bypass capsules, or emulate battle.
module BlueGalarBudewNativeDriver
  class << self
    attr_accessor :mode,:accepted_targets,:observed_moves,:observed_sides
  end
  STATUS_ONLY=[:GROWL,:TAILWHIP,:LEER,:SANDATTACK,:DEFENSECURL,:SPLASH].freeze
  ATTACK=[:LOWKICK,:ROCKSMASH,:DOUBLEKICK,:WATERGUN,:EMBER,:BRANCHPOKE,:PECK,:TACKLE,:SCRATCH].freeze

  def self.preferred_move(mon)
    candidates=mode==:observe_real_loss ? STATUS_ONLY : ATTACK
    chosen=candidates.each.lazy.map{|id|mon.moves.index{|move|move.id==id && move.pp>0}}.find{|v|!v.nil?}
    raise "prepared disposable party lacks a native move for this test case" unless chosen
    chosen
  end

  module TargetTap
    def trigger?(key,*args)
      p=BlueGalarBudewNativeDriver
      core=BlueGalarG01R
      if p.mode && core.battle_mode && core.battle_scene &&
        caller_locations(1,9).find{|l|l.base_label!="trigger?"}&.base_label=="pbChooseTarget"
        sprites=core.battle_scene.instance_variable_get(:@sprites)
        selected=sprites["targetWindow"]&.index
        if selected.is_a?(Integer)&&selected>=0
          if selected.odd?
            if key==Input::USE
              p.accepted_targets<<selected
              return true
            end
          elsif key==Input::UP
            return true
          end
          return false if [Input::LEFT,Input::RIGHT,Input::UP,Input::DOWN,Input::BACK,Input::USE].include?(key)
        end
      end
      super
    end
  end
end

# Isolated test-party conditions only, never part of story runtime.
module BlueGalarBudewDisposableSetup
  def self.check!
    ok=ENV["GITHUB_ACTIONS"]=="true" && ENV["BLUE_GALAR_L_MODE"]=="weald_continue" &&
      ENV["BLUE_GALAR_G02_BUDEW_PROOF"]=="1" && $player && $player.save_slot=="File A" &&
      $game_map && $game_map.map_id==7102 && BlueGalarG01W.writes.empty? &&
      !($game_temp.in_battle || $game_temp.player_transferring)
    raise "isolated Budew test party setup cannot touch any other state" unless ok
  end

  def self.prepare
    check!
    starter=BlueGalarApprovedOpening.starter_receipt
    old=$player.party
    mon=old.find{|p|p.personalID==starter[:personal_id] && p.owner.id==$player.id}
    raise "authentic first partner missing" unless mon && old.length==1 && mon.level<=12
    # Authored legal level 12 disposable test-party starting point. Stock
    # level-up/autolearn and stats, no opponent changes or chosen outcome.
    mon.level=12
    mon.reset_moves
    # The pinned Decades data can put more than four moves at Lv1.
    # Keep one real level-up action for each scenario on this QA party.
    level_legal=mon.getMoveList.select{|level,id| level>0 && level<=mon.level && GameData::Move.try_get(id)}.map(&:last)
    statuses=BlueGalarBudewNativeDriver::STATUS_ONLY
    attacks=BlueGalarBudewNativeDriver::ATTACK
    [statuses,attacks].each do |options|
      next unless (mon.moves.map(&:id)&options).empty?
      picked=(options&level_legal).first
      raise "no level-legal Hotel QA action for #{mon.species}; candidates=#{level_legal.inspect}" unless picked
      mon.learn_move(picked)
    end
    mon.calc_stats
    mon.heal
    known=mon.moves.map(&:id)
    raise "invalid prepared Hotel QA move set #{mon.species}: #{known.inspect}" unless
      !(known&statuses).empty? && !(known&attacks).empty? && (known-level_legal).empty?
    BlueGalarG01R.checkpoint("hotel-disposable-trained-#{mon.species}-level12-#{known.join(',')}")
  end

  def self.damage_for_loss
    check!
    # Model entering the second fight after a bad route: one HP on an
    # isolated prepared party. A genuine native enemy hit, not a forced
    # result, must cause the actual blackout and then local recovery.
    party=$player.party
    raise "bad isolated damaged party" unless party.length==1&&party.first.able?
    party.first.hp=1
    BlueGalarG01R.checkpoint("hotel-disposable-battle-two-starting-hp1")
  end
end

# Real Windows, disposable-only first Hotel proof. No engine outcomes or
# stats overwritten, no run recorded when a stock scene did not execute.
module BlueGalarG01LWindows
  def self.qa_budew_answer(key)
    q=BlueGalarG02Choice
    q.key,q.used,q.since=key,false,System.uptime
    yield
    need(q.used,"native Budew prompt did not process the selected key")
  ensure
    q.key=nil if q
  end

  def self.qa_budew_run_battle(e,stand,mode,want_pos,want_result)
    p=BlueGalarG01R
    taste=BlueGalarBudewNativeDriver
    cash_before=$player.money
    taste.mode=mode
    taste.accepted_targets=[]
    p.battle_mode=true
    p.battle_ops=0
    p.fight_moves=[]
    p.engine_end=nil
    p.engine_starts=0
    p.engine_roster=nil
    p.engine_faints=nil
    p.battle_messages=[]
    p.target_window=nil
    p.battle_scene=nil
    p.next_heartbeat=System.uptime+10
    p.battle_deadline=System.uptime+180
    g02_walk(*stand)
    qa_budew_answer(Input::USE) do
      g02_native_action(e,[7102,*stand],8,want_pos)
    end
    visit=BlueGalarBudewFirstNight.active
    r=visit.last_attempt
    need(r && r[:owner]==$player.id && r[:jersey]==BlueGalarMotostokeFirstVisit.active.jersey &&
      r[:stock_outcome]==want_result && p.engine_starts==1 && p.engine_end==want_result &&
      p.battle_ops>0 && !p.fight_moves.empty?,
      "Budew result lacked genuine same-owner native battle/UI receipt")
    need($PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,
      "Budew battle leaked a stock companion or battle rule")
    cash_after=$player.money
    need(cash_before.is_a?(Integer) && cash_after.is_a?(Integer) &&
      cash_before>=0 && cash_after>=0 && (want_result==1 ? cash_after>cash_before :
      (cash_before==0 ? cash_after==0 : cash_after<cash_before)),
      "native battle payment direction is wrong: event=#{e} result=#{want_result} #{cash_before}->#{cash_after}")
    [r,taste.accepted_targets.dup,[cash_before,cash_after].freeze]
  ensure
    if p
      p.battle_mode=false
      p.target_window=nil
      p.battle_scene=nil
    end
    taste.mode=nil if taste
  end

  def self.qa_budew_native_match_after_registration
    visit=BlueGalarBudewFirstNight.active
    ctx=$PokemonGlobal
    id=$player
    jersey=BlueGalarMotostokeFirstVisit.active.jersey
    statekey=BlueGalarBudewFirstNight::KEY
    need(jersey=="000" && pos[0]==7002 && ctx.pokecenterMapId==7100 &&
         [ctx.pokecenterX,ctx.pokecenterY,ctx.pokecenterDirection]==[14,7,8],
         "Hotel proof requires a real issued uniform and the earlier local clinic contact")
    Input.singleton_class.prepend(BlueGalarBudewNativeDriver::TargetTap)
    g02_rail_action(:city_hotel)
    need(native_colors>4 && pos==[7102,13,19] && !visit.rested?(ctx),"wrong native Inn entry")
    BlueGalarBudewDisposableSetup.prepare
    g02_walk(12,12)
    g02_native_action(7332,[7102,12,12],8,[7102,12,12])
    before=$player.money
    g02_walk(10,14)
    qa_budew_answer(Input::BACK){g02_native_action(7333,[7102,10,14],8,[7102,10,14])}
    need(ctx.instance_variable_get(statekey)[:step]==:briefed && $player.money==before && !visit.last_attempt,
         "declining the first Yell match created combat, prize or progression")
    _win_a,_targets_a,paid_a=qa_budew_run_battle(7333,[10,14],:native_attacks,[7102,10,14],1)
    progress=ctx.instance_variable_get(statekey)
    need(progress && progress[:step]==:single_a,"first authentic Yell win did not advance only the first stage")
    BlueGalarBudewDisposableSetup.damage_for_loss
    loss,_loss_targets,fee_b=qa_budew_run_battle(7334,[16,14],:observe_real_loss,[7100,14,7],2)
    need(loss[:stock_can_lose]==false && ctx.equal?($PokemonGlobal) && id.equal?($player) &&
      progress.equal?(ctx.instance_variable_get(statekey)) && !visit.rested?(ctx) &&
      BlueGalarMotostokeFirstVisit.active.jersey==jersey,
      "real blackout changed owner, jersey, prior win, or opened the ceremony")
    g02_rail_action(:center_city)
    g02_walk(55,22)
    g02_native_action(7325,[7002,55,22],8,[7002,55,16])
    g02_rail_action(:city_hotel)
    prior_cash=$player.money
    g02_walk(10,14)
    g02_native_action(7333,[7102,10,14],8,[7102,10,14])
    need(progress.equal?(ctx.instance_variable_get(statekey))&&$player.money==prior_cash,
      "revisiting a defeated grunt rewrote earlier progress or rewarded it twice")
    _win_b,_targets_b,paid_b=qa_budew_run_battle(7334,[16,14],:native_attacks,[7102,16,14],1)
    multi,targets,paid_multi=qa_budew_run_battle(7335,[13,14],:native_attacks,[7102,13,14],1)
    need(multi[:actor]==:yell_multi && !targets.empty? && targets.all?(&:odd?),
      "Hop's multi match lacked real opponent targets")
    g02_walk(15,13)
    g02_native_action(7336,[7102,15,13],8,[7102,15,13])
    g02_walk(13,5)
    qa_budew_answer(Input::USE){g02_native_action(7337,[7102,13,5],8,[7102,13,5])}
    need(visit.rested?(ctx)&&id.equal?($player)&&BlueGalarMotostokeFirstVisit.active.jersey==jersey &&
      BlueGalarG01W.writes.empty? && !$PokemonGlobal.partner && $game_temp.battle_rules.empty?,
      "legitimate Inn check-in or protected same-owner retry postcondition failed")
    g02_rail_action(:hotel_city)
    ledger=[paid_a,fee_b,paid_b,paid_multi].freeze
    need(before==ledger.first[0] && ledger.each_cons(2).all?{|a,b|a[1]==b[0]} &&
      ledger.last[1]==$player.money,"funds changed outside signed Hotel native battle outcomes: #{ledger.inspect}")
    delta=ledger.sum{|a,b|b-a}
    need(before+delta==$player.money,"Hotel native payment ledger failed reconciliation")
    BlueGalarG01R.checkpoint("g02-native-hotel-battle-settlement-#{ledger.map{|a,b|b-a}.join(',')}")
    @g02_budew_loss_and_retry_native=true
    [delta,$player.money].freeze
  end
end
