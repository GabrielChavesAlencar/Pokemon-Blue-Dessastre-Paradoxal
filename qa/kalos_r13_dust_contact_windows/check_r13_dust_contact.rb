# Authored north Route 13 dust: native movement, RGSS render and lifecycle.
module KalosR13DustContactWindowsProof
  MARKER="KALOS_WINDOWS_R13_DUST_CONTACT_NATIVE_OK:AUTHORED_MOUND_NATURAL_CHASE_ONE_LIVE_WILD_RUN_PHYSICAL_RETURN"
  COUNTS={"W"=>40,"T"=>2,"Z"=>5,"C"=>1}.freeze
  KEYS=%w[COUMARINE_ALTA R13_NORTE].freeze
  ZONES=[[8,10,12,12],[18,8,20,10],[18,15,22,17]].freeze
  def self.check(ok,msg); raise "Kalos R13 dust QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.read(dust,key); dust.instance_variable_get(key); end

  # Diagnostic only. A failed whole-party byte comparison still reports
  # which fields differ, including any unexpected change to stock legacy data.
  def self.party_delta(expected_bytes)
    expected=Marshal.load(expected_bytes)
    current=$player.party
    return "party_count=#{expected.size}->#{current.size}" unless expected.size==current.size
    expected.zip(current).map do |before,after|
      keys=before.instance_variables | after.instance_variables
      diff=keys.filter_map do |key|
        old=before.instance_variable_get(key); new=after.instance_variable_get(key)
        before_exists=before.instance_variable_defined?(key)
        after_exists=after.instance_variable_defined?(key)
        next if before_exists==after_exists && Marshal.dump(old)==Marshal.dump(new)
        describe=->(value,exists) do
          next "unset" unless exists
          [NilClass,TrueClass,FalseClass,Integer,Symbol].any? { |kind| value.is_a?(kind) } ? value.inspect : value.class.to_s
        end
        "#{key}=#{describe.call(old,before_exists)}->#{describe.call(new,after_exists)}"
      end
      "#{before.species}/#{after.species}:#{diff.join(',')}"
    end.join(";")
  end

  # Stock Pokemon accessors lazily cache these native values. The pinned
  # Enhanced Pokemon UI Legacy Data wrapper counts one successful pbRun.
  # Read the live getters without assigning them; model only the expected
  # successful native retreat on an independent copy of the initial party.
  def self.prepare_party_snapshots(lead)
    check($player.party.size==1 && $player.party.first.equal?(lead),"stock lead snapshot identity changed")
    lead.gender
    lead.shiny?
    lead.super_shiny?
    lead.ability_index
    lead.ability_id
    legacy=lead.legacy_data
    check(legacy.is_a?(Hash) && legacy[:retreat_count]==0,"fresh stock retreat counter missing")
    before=Marshal.dump($player.party)
    detached=Marshal.load(before)
    check(!detached.first.equal?(lead) && !detached.first.legacy_data.equal?(legacy),"expected party is not detached")
    detached.first.legacy_data[:retreat_count]+=1
    check(legacy[:retreat_count]==0,"expected-flee snapshot changed the live stock counter")
    [before,Marshal.dump(detached)]
  end

  def self.active?; @active; end
  def self.selected; @selected; end

  class NativeBattleFault < Exception; end

  module FaultWitness
    def logonerr(&block)
      return super unless KalosR13DustContactWindowsProof.active?
      super do
        begin
          block.call
        rescue StandardError => error
          raise NativeBattleFault,"native dust encounter error",cause:error
        end
      end
    end
  end

  module WildWitness
    def start_core(*args)
      return super unless KalosR13DustContactWindowsProof.active?
      KalosR13DustContactWindowsProof.accept_roll(args)
      started=System.uptime
      answer=super
      KalosR13DustContactWindowsProof.record_result(answer,System.uptime-started)
      answer
    end
  end

  module VisualWitness
    def create_battle_scene
      scene=super
      return scene unless KalosR13DustContactWindowsProof.active?
      KalosR13DustContactWindowsProof.check(scene.is_a?(Battle::Scene),"stock animated battle scene missing")
      scene.extend(NativeInputWitness)
    end
  end

  module NativeInputWitness
    def pbStartBattle(battle)
      super
      @foes=battle.pbParty(1).compact
      KalosR13DustContactWindowsProof.confirm_live(battle,@foes)
    end
    def pbCommandMenu(index,*)
      KalosR13DustContactWindowsProof.check(@battle.pbOwnedByPlayer?(index),"trying to command a wild foe")
      KalosR13DustContactWindowsProof.run_command
      3 # Run on the original stock command menu; battle engine owns the result.
    end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbFightMenu(*); raise "Unexpected Fight input in native dust QA"; end
    def pbEndBattle(result)
      KalosR13DustContactWindowsProof.record_finish(result,@battle,@foes)
      super
    end
  end

  def self.accept_roll(args)
    valid=args.length==2 && BlueKalosR13DustBindings::DIRTS.any? { |_,species,lo,hi|
      args.first==species && args.last.is_a?(Integer) && args.last.between?(lo,hi)
    }
    check(valid && @selected.nil? && BlueKalosR13Dust.route_map && $PokemonGlobal.partner.nil?,
      "unexpected or repeated original DustContact battle request #{args.inspect}")
    @selected=args.dup
    trace("KALOS_NATIVE_R13_DUST_AUTHOR_ROLL #{@selected.inspect}")
  end

  def self.confirm_live(battle,foes)
    check(@selected && battle.decision==0 && battle.wildBattle? && battle.singleBattle? &&
      battle.pbParty(0).find { |p| p.equal?(@lead) } && foes.length==1 && foes.first.hp>0 &&
      [foes.first.species,foes.first.level]==@selected,
      "stock live wild fight differs from original dust table: #{foes.map { |m| [m.species,m.level,m.hp] }.inspect}")
    trace("KALOS_NATIVE_R13_DUST_LIVE #{foes.map { |m| [m.species,m.level,m.hp] }.inspect}")
  end

  def self.run_command
    @commands+=1
    check(@commands==1,"Run did not escape after one real selected command")
    trace("KALOS_NATIVE_R13_DUST_RUN_COMMAND")
  end

  def self.record_finish(result,battle,foes)
    check(@battle_end.nil? && foes.length==1,"wrong native battle scene termination")
    @battle_end=[result,battle.decision,[foes.first.species,foes.first.level],foes.first.hp]
    trace("KALOS_NATIVE_R13_DUST_SCENE_END #{@battle_end.inspect}")
  end

  def self.record_result(answer,elapsed)
    check(@return_code.nil? && answer.is_a?(Integer) && elapsed>0 && elapsed<=100,
      "unexpected or over-budget native WildBattle return #{answer.inspect} / #{elapsed}s")
    @native_battle_seconds+=elapsed
    @return_code=answer
    trace("KALOS_NATIVE_R13_DUST_WILD_RETURN #{answer} seconds=#{elapsed.round(3)}")
  end

  def self.nearest_step(scene,map,target,in_zone)
    point=at[1,2]
    rated=DIR.keys.filter_map do |direction|
      dx,dy=DIR.fetch(direction)
      pos=[point[0]+dx,point[1]+dy]
      next if !BlueKalosR13Dust.zone([ZONES.first],pos) && (in_zone || pos!=[12,9])
      next unless $game_player.passable?(*point,direction)
      [BlueKalosR13Dust.distance(pos,target),direction]
    end
    check(rated.any?,"no original passable path toward #{target.inspect}")
    best=rated.min_by(&:first)
    check(best.first<BlueKalosR13Dust.distance(point,target),"native pursuit is not progressing")
    walk(scene,map,*point,best.last)
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_R13_DUST_CONTACT_RESULT")); game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosR13Dust) && !defined?(BlueRegionalPolicy) && !defined?(BlueRegions),"requires detached stock Windows")
    @trace=File.join(root,"stages.txt"); trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    source=File.readlines("Data/r13-dust-contact-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(KEYS.include?(key) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=source.to_h
    check(source.length==2 && ids.keys==KEYS && ids.values.uniq.length==2,"wrong two original map scope")
    hill,north=ids.values_at(*KEYS)
    steps=File.readlines("Data/r13-dust-contact-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(COUNTS.key?(op) && row.length==(op=="T" ? 9 : 4),"bad dust itinerary")
      ints=row.map { |v| Integer(v,10) }
      check(ids.value?(ints.first) && (op!="T" || ids.value?(ints[5])),"out-of-scope map")
      [op,ints]
    end
    enter=[hill,18,22,4,2,north,13,1,2]; leave=[north,13,1,1,8,hill,18,22,8]
    spec=[["T",enter],["Z",[north,12,9,2]],["Z",[north,12,10,4]],["Z",[north,11,10,2]],
      ["Z",[north,11,11,6]],["Z",[north,12,11,8]],["C",[north,12,10,8]],["T",leave]]
    check(steps.reject { |op,_| op=="W" }==spec &&
      COUNTS.all? { |op,n| steps.count { |k,_| k==op }==n },"wrong original dune itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb KalosRoute12Surf.rb KalosCoumarineCoast.rb KalosCoumarineRail.rb KalosCoumarineGym.rb KalosRoute13Fly.rb KalosPowerPlant.rb KalosR13DustBindings.rb KalosR13Dust.rb].each { |f| load File.join(game,"Data",f) }
    rail=BlueKalosCoumarineRail
    Game.start_new
    check(!Input.press?(Input::CTRL) && $PokemonGlobal.blue_regions.nil? && !rail.ready? &&
          !File.exist?("Data/blue-kanto-install.json") && !File.exist?("Data/blue-kalos-r12-surf-ready.txt"),"fresh isolated local checkpoint required")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags && flags.empty? && rail.flags.nil?,"wrong fresh Coumarine checkpoint")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior Sycamore/Route 7 checkpoint rejected")
    %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior fossil/Cyllage checkpoint rejected")
    BlueKalosGeosenge::FLARE_KEYS.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    surf=BlueKalosRoute12Surf
    check(BlueKalosGeosenge.r11_open? && rail.flags.equal?(flags) && !surf.ready? && !surf.route_open?,"prior checkpoint did not expose native rail record or improperly opened Route 12")
    gym=BlueKalosCoumarineGym; route=BlueKalosRoute13Fly
    check(BlueRegions.award(state,"KALOS","RUMBLE"),"prior Rumble receipt rejected")
    flags.merge!("coumarine_rival_won"=>true,"coumarine_trellis_west"=>true,"coumarine_trellis_east"=>true)
    marker=route::READY_FILE
    check(gym.flags.equal?(flags) && route.flags.equal?(flags) && !gym.plant_open? && !route.route_open? &&
      !route.ready? && !File.exist?(marker) && !File.symlink?(marker) && fly_disabled?(route),
      "cold Route 13 must deny without Plant; no shared Fly policy or bindings")
    dust=BlueKalosR13Dust; power=BlueKalosPowerPlant
    check(BlueKalosR13DustBindings::ZONES=={north=>ZONES} &&
      BlueKalosR13DustBindings::DIRTS==[[40,:DUGTRIO,26,28],[40,:TRAPINCH,26,28],[20,:GIBLE,26,28]] &&
      BlueKalosR13DustBindings::DIRTS.all? { |_,species,_,_| GameData::Species.try_get(species) } &&
      dust::STEPS_TO_MOUND==5 && dust::MOUND_STEPS==11 && !dust.ready? && !dust.install,
      "exact author dust table or readiness preflight changed")
    check(BlueRegions.award(state,"KALOS","PLANT"),"prior Ramos Plant receipt rejected")
    flags["coumarine_ramos_won"]=true
    check(gym.plant_open? && route.route_open? && power.flags.equal?(flags) && !power.ready? &&
      power.crisis_phase==:power_cut && !route.ready? && fly_disabled?(route),
      "verified prior gate rejected or a nonlocal policy started")
    lead=Pokemon.new(:CROBAT,100)
    $player.party.replace([lead])
    check(lead.types.include?(:FLYING) && !lead.fainted? && !BattleCreationHelperMethods.skip_battle? &&
      !Input.press?(Input::CTRL) && $game_switches[97]!=true,
      "native airborne controlled lead cannot initiate a real wild battle")
    @lead=lead
    @active=false; @selected=nil; @battle_end=nil; @return_code=nil; @commands=0; @native_battle_seconds=0.0
    WildBattle.singleton_class.prepend(WildWitness)
    BattleCreationHelperMethods.singleton_class.prepend(VisualWitness)
    PBDebug.singleton_class.prepend(FaultWitness)
    state_copy=Marshal.load(Marshal.dump(state)); badges=$player.badges.dup
    bag=Marshal.dump($bag); money=$player.money
    party_before,party_after_flee=prepare_party_snapshots(lead)
    burn=$bag.quantity(:BURNHEAL); weather=$game_screen.weather_type
    mark=dust::READY_FILE
    check(!File.exist?(mark) && !File.symlink?(mark),"dust marker already present")
    $map_factory.setup(hill); $game_player.moveto(19,12)
    scene,old=Scene_Map.new,$scene
    visited=[]; entered=0; cleared=false; rendered=nil; bitmap=nil
    begin
      $scene=scene; scene.send(:createSpritesets)
      File.open(mark,"wx") { |f| f.write(dust::READY_VALUE) }
      check(dust.ready? && dust.install && Game_Player.ancestors.count(dust::LocalGust)==1 && !dust.route_map,
        "original scoped dust hook installation failed or leaked to Coumarine")
      trace("KALOS_NATIVE_R13_DUST_PRIOR_PLANT_RECEIPT_RESTORED_NOT_REPLAYED")
      steps.each do |op,row|
        party=(@return_code==3 ? party_after_flee : party_before)
        guards={
          map: at==row[0,3], scene: $scene.equal?(scene), same_story: $PokemonGlobal.blue_regions.equal?(state),
          story: state.eql?(state_copy), badges: $player.badges==badges,
          bag: Marshal.dump($bag)==bag, party: Marshal.dump($player.party)==party,
          money: $player.money==money, weather: $game_screen.weather_type==weather,
          burn_heal: $bag.quantity(:BURNHEAL)==burn, partner: $PokemonGlobal.partner.nil?,
          rules: $game_temp.battle_rules.empty?, power_ready: !power.ready?, power_phase: power.crisis_phase==:power_cut,
          unrelated_fly: fly_disabled?(route), unrelated_surf: !surf.route_open?
        }
        failed=guards.reject { |_,ok| ok }.keys
        unless failed.empty?
          detail={
            current_scene: $scene.class.to_s, same_scene: $scene.equal?(scene),
            party_delta: failed.include?(:party) ? party_delta(party) : nil,
            current_weather: $game_screen.weather_type, expected_weather: weather,
            battle_rule_keys: $game_temp.battle_rules.keys, post_flee: @return_code
          }
          trace("KALOS_NATIVE_R13_DUST_GUARD_DIFF #{detail.inspect.dump}")
        end
        check(failed.empty?,"op=#{op} failed=#{failed.inspect} expected=#{row[0,3].inspect} actual=#{at.inspect}")
        case op
        when "T"
          gate(row,north) if row==enter
          transfer(scene,row); frame(scene); visited<<$game_map.map_id
          check((row==enter ? dust.route_map&.first.equal?($game_map) : dust.route_map.nil?) &&
            !read(dust,:@mound) && !read(dust,:@sprite),"native dust scope did not follow physical map transition")
        when "W"
          walk(scene,*row); frame(scene)
          check(!read(dust,:@mound) && !read(dust,:@sprite) && !read(dust,:@pending),
            "dust spawned outside the original rectangle")
        when "Z"
          walk(scene,*row); frame(scene); entered+=1
          check(dust.zone(ZONES,at[1,2])==ZONES.first && !read(dust,:@pending),"wrong true dust terrain")
          trace("KALOS_NATIVE_R13_DUST_ZONE_STEP #{entered} native_count=#{read(dust,:@steps).inspect}")
          if entered<5
            check(read(dust,:@steps)==entered && !read(dust,:@mound) && !read(dust,:@sprite),"mound spawned before the fifth actual step")
          else
            mound=read(dust,:@mound); rendered=read(dust,:@sprite); bitmap=rendered&.bitmap
            check(mound.is_a?(Hash) && mound[:rect]==ZONES.first && mound[:life]==11 &&
              dust.zone(ZONES,mound[:position])==ZONES.first && dust.distance(mound[:position],at[1,2])>=2 &&
              rendered.is_a?(Sprite) && !rendered.disposed? && bitmap.is_a?(Bitmap) && !bitmap.disposed? &&
              bitmap.width==20 && bitmap.height==12 && bitmap.get_pixel(1,9).alpha>0,
              "no live native dust mound/render at exact fifth step")
          end

        when "C"
          check(entered==5 && rendered && bitmap && @selected.nil? && @battle_end.nil?,
            "native pre-chase mound proof missing or battle already called")
          @active=true
          chase_moves=0
          begin
            while @return_code.nil?
              mound=read(dust,:@mound)
              check(mound && mound[:rect]==ZONES.first && chase_moves<3,"native mound did not permit ordinary pursuit in three steps")
              nearest_step(scene,north,mound.fetch(:position),true)
              frame(scene); chase_moves+=1
            end
          ensure
            @active=false
          end
          check(chase_moves.between?(1,3) && @return_code==3 && @commands==1 &&
            @battle_end && @battle_end[0,3]==[3,3,@selected] && @battle_end[3]>0 &&
            !read(dust,:@mound) && !read(dust,:@pending) && rendered.disposed? && bitmap.disposed?,
            "no real single flee with one authored living wild foe: #{@battle_end.inspect}/#{@return_code.inspect}")
          check(lead.legacy_data[:retreat_count]==1 && Marshal.dump($player.party)==party_after_flee,
            "stock successful flee must update only its retreat counter: #{party_delta(party_after_flee)}")
          trace("KALOS_NATIVE_R13_DUST_TRUE_CONTACT #{chase_moves} STEPS #{@selected.inspect} FLED_NATIVE_3 LEGACY_RETREAT_PLUS_ONE")
          return_moves=0
          while at[1,2]!=[12,9]
            check(return_moves<4,"native point of contact not within four dry exit steps")
            nearest_step(scene,north,[12,9],false)
            frame(scene); return_moves+=1
            check(!read(dust,:@mound) && !read(dust,:@pending),"second mound appeared on bounded exit")
          end
          check(return_moves.between?(1,4) && !dust.zone(ZONES,at[1,2]) && !read(dust,:@sprite),
            "exit did not settle at bounded dry checkpoint")
          cleared=true
        end
      end
      check(cleared && visited==[north,hill] && at==[hill,19,12] && dust.route_map.nil?,
        "authored dry return or native dust disposal incomplete")
    ensure
      @active=false
      File.delete(mark) if File.file?(mark) && !File.symlink?(mark)
      scene.send(:disposeSpritesets); $scene=old
    end
    check(state.eql?(state_copy) && Marshal.dump($player.party)==party_after_flee &&
      !dust.ready? && !route.ready? &&
      !defined?(BlueKalosPowerGenerator) && !defined?(BlueKalosBallFactory),
      "unexpected readiness or nonlocal progression after disposal")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.fly_disabled?(route)
    !defined?(BlueRegionalPolicy) && !defined?(BlueKalosFlyBindings) &&
      !File.exist?(route::POLICY_FILE) && !File.symlink?(route::POLICY_FILE) &&
      !route.policy_enabled? && route.field_result==:unavailable
  end

  def self.gate(row,north)
    e=event(row,1)
    check(e.name=="Kalos Portal R13_NORTE" && e.list.map { |c| [c.code,c.indent,c.parameters] }==
      [[111,0,[12,"BlueKalosRoute13Fly.route_open?"]],[201,1,[0,north,13,1,2,0]],
       [0,1,[]],[411,0,[]],[355,1,["BlueKalosRoute13Fly.route_blocked"]],[0,1,[]],[412,0,[]],[0,0,[]]],
       "wrong original Plant-only route gate")
    e
  end

  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def self.frame(scene); Graphics.update; Input.update; scene.update; end
  def self.walk(scene,map,x,y,d)
    dx,dy=DIR.fetch(d)
    check($game_player.passable?(x,y,d),"authored step blocked at #{map}/#{x},#{y}")
    $game_player.move_generic(d,true)
    started=System.uptime
    native_before=@native_battle_seconds
    while $game_player.moving? || $game_player.jumping?
      frame(scene)
      # The contact frame synchronously runs the real wild battle/animations.
      # Exclude only its measured elapsed interval from the movement budget.
      elapsed=System.uptime-started-(@native_battle_seconds-native_before)
      check(elapsed<3,"footstep stalled map=#{map} from=#{[x,y].inspect} to=#{at.inspect} elapsed=#{elapsed.round(3)} result=#{@return_code.inspect}")
    end
    check(at==[map,x+dx,y+dy],"ordinary footstep landed elsewhere")
  end
  def self.event(row,trigger)
    map,x,y,id,d=row
    e=$game_map.events[id]
    dx,dy=DIR.fetch(d)
    check(e && [e.x,e.y,e.trigger]==[x+dx,y+dy,trigger],"missing authored #{map}/#{id}")
    e
  end
  def self.transfer(scene,row)
    _map,x,y,_id,d,dest,tx,ty,facing=row
    e=event(row,1)
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"did not step on native author portal at #{x},#{y}")
    due=System.uptime+8
    loop do
      frame(scene)
      break if at==[dest,tx,ty] && $game_player.direction==facing &&
        !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"native author transition did not settle")
    end
  end
end
