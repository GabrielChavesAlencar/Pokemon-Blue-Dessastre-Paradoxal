# Actual engine-observed forest battles. This module drives menu input only;
# never writes the player's party, XP, result, or any chapter event receipt.
module BlueGalarG01V
  class << self
    attr_accessor :kind,:desired,:window,:scene,:last_message,:commands,:moves,
                  :records,:started,:finished,:limit,:foe_sprite_hidden
  end
  module BattleTap
    def pbStartBattle(*args)
      p=BlueGalarG01V
      return super unless p.kind
      p.started+=1
      foe=@party2.first
      seen=[foe.species,foe.level]
      scope=p.kind
      BlueGalarG01R.checkpoint("g01v-native-battle-start-#{scope}-#{seen.join('-')}")
      r=super
      p.finished+=1
      p.records<<[scope,seen,r,p.commands.dup,p.moves,
                  respond_to?(:weald_finished?) && weald_finished?]
      BlueGalarG01R.checkpoint("g01v-native-battle-end-#{scope}-#{r}")
      r
    end
  end
  module Menus
    def pbCommandMenuEx(index,texts,*args)
      p=BlueGalarG01V
      return super unless p.kind
      if p.kind==:fog
        sprites=instance_variable_get(:@sprites)
        status=sprites.fetch("dataBox_1")
        figure=sprites.fetch("pokemon_1")
        p.foe_sprite_hidden=(!status.visible && status.opacity==0 && figure.color.alpha>0)
        raise "native fog HUD reopened the hidden identity" unless p.foe_sprite_hidden
      end
      p.desired=(p.kind==:fog && p.commands.include?(3)) ? 0 : 3
      p.window=:command
      p.scene=self
      answer=super
      raise "native forest menu returned unexpected input" if answer!=p.desired
      p.commands<<answer
      answer
    ensure
      p.window=nil if p&.kind
    end
    def pbFightMenu(index,*args,&block)
      p=BlueGalarG01V
      return super unless p.kind==:fog
      p.window=:move
      p.scene=self
      p.desired=0
      super(index,*args) do |actual|
        accepted=block.call(actual)
        p.moves+=1 if accepted && actual==0
        accepted
      end
    ensure
      p.window=nil if p&.kind
    end
  end
  module Buttons
    def update(*args)
      p=BlueGalarG01V
      if p.kind && System.uptime>p.limit
        raise "native forest engagement timed out at "+caller_locations(1,7).map(&:base_label).join(">")
      end
      super
    end
    def trigger?(key,*args)
      p=BlueGalarG01V
      if p.kind
        caller_name=caller_locations(1,12).find{|l|l.base_label!="trigger?"}&.base_label
        label=p.window==:command ? "pbCommandMenuEx" : "pbFightMenu"
        if p.window && p.scene && label==caller_name
          w=p.scene.instance_variable_get(:@sprites)[p.window==:command ? "commandWindow" : "fightWindow"]
          if w && w.index.is_a?(Integer)
            have=w.index
            want=p.desired
            return true if have==want && key==Input::USE
            if have!=want
              dir=(have/2!=want/2) ? (have/2<want/2 ? Input::DOWN : Input::UP) :
                                    (have%2<want%2 ? Input::RIGHT : Input::LEFT)
              return true if key==dir
            end
          end
        elsif key==Input::USE && ["pbDisplayMessage","pbDisplay","pbDisplayPausedMessage",
          "pbShowCommands","pbMessageDisplay","pbTopRightWindow"].include?(caller_name) &&
          System.uptime-p.last_message.to_f>0.19
          p.last_message=System.uptime
          return true
        end
      end
      super
    end
  end
end

module BlueGalarG01LWindows
  def self.g01v_bind_story(rev,verify_map,patched,roles)
    rescue_gate=BlueGalarWealdNativeRecovery
    stock_before=[$player,$PokemonGlobal,$game_temp]
    verify_home=proc do
      raw=load_data("Data/Map7021.rxdata")
      role=roles.fetch(raw.tileset_id)
      tiles=(0...raw.data.zsize).map{|z|raw.data[7,7,z]}.reject{|v|v.zero?}
      raw.is_a?(RPG::Map) && raw.width==39 && raw.height==14 &&
        role.tileset_name=="QA_Galar_Home_7021" &&
        BlueGalarG01U.plane_bytes[7021]==Marshal.dump(raw.data) &&
        !tiles.empty? && tiles.all?{|t|(role.passages[t]&15)!=15 && role.terrain_tags[t]!=10} &&
        raw.events.keys.sort==[1,7208] && raw.events.values.none?{|event|[event.x,event.y]==[7,7]} &&
        $player.equal?(stock_before[0]) && $PokemonGlobal.equal?(stock_before[1]) && $game_temp.equal?(stock_before[2])
    end
    rescue_gate.bind!(verified_home:verify_home)
    look=proc do |_starter|
      GameData::Species.exists?(:ZACIAN) && pbResolveBitmap("Graphics/Pokemon/Front/ZACIAN") ? :ZACIAN : nil
    end
    recover_at=proc{|map,player|map.equal?($game_map) && player.equal?($game_player) && rescue_gate.arrived?}
    BlueGalarWealdChapter.attach!(revision:rev,verify_map:verify_map,appearance:look,recover_at:recover_at)
    p=BlueGalarG01V
    Battle.prepend(p::BattleTap)
    Battle::Scene.prepend(p::Menus)
    Input.singleton_class.prepend(p::Buttons)
    p.records=[]
    p.started=p.finished=0
  end

  def self.g01v_state
    $PokemonGlobal.instance_variable_get(BlueGalarWealdChapter::KEY)
  end

  def self.g01v_touch
    p=BlueGalarG01V
    c=BlueGalarWealdChapter
    now=pos
    coming=$game_map.events.values.select(&:starting)
    return if coming.empty?
    need(coming.size==1,"multiple queued native Player Touch handlers")
    e=coming.first
    pair=c::CONTACT.find{|key,row|row[0]==7022 && row[1]==e.id && row[5]==1}
    need(pair && now==[7022,e.x,e.y] && e.trigger==1,"native motion did not queue the exact authored touch")
    key,row=*pair
    i=pbMapInterpreter
    i.setup_starting_event
    need(i.running? && i.get_self.equal?(e),"native interpreter did not choose its own authored Player Touch")
    before=g01v_state
    target=c::BEATS[before[:next]]
    learned=$player.party.first
    pocket=$bag.quantity(:POKEBALL)
    exp=learned.exp
    pp=learned.moves.map{|m|[m.id,m.pp]}
    native_stats=[$stats.wild_battles_won,$stats.wild_battles_lost,$stats.blacked_out_count]
    stock_center=BlueGalarWealdNativeRecovery::KEYS.map{|k|$PokemonGlobal.public_send(k)}
    owned=[learned.hp,learned.totalhp,$player.party.size,$player.money]
    dex=[[:ZACIAN,:ZAMAZENTA].map{|species|$player.pokedex.seen?(species)},
         [:ZACIAN,:ZAMAZENTA].map{|species|$player.pokedex.owned?(species)}]
    uses=p.records.size
    deadline=System.uptime+145
    p.kind=(key==target && (c::WILD.include?(key)||key==:fog)) ? key : nil
    if p.kind
      need(BlueGalarWealdNativeRecovery.safe_home?,"early authored forest wild route lacks authentic native house recovery")
      p.commands=[]
      p.moves=0
      p.last_message=0
      p.limit=deadline
    end
    BlueGalarG01U.dialogue=true
    BlueGalarG01U.closed=0
    begin
      while i.running?
        Graphics.update
        Input.update
        i.update
        need(System.uptime<deadline,"native chapter Player Touch did not settle")
      end
    ensure
      BlueGalarG01U.dialogue=false
      p.kind=nil
    end
    need(BlueGalarWealdNativeRecovery::KEYS.map{|k|$PokemonGlobal.public_send(k)}==stock_center,
         "scoped native recovery modified ongoing save state")
    if now!=pos
      BlueGalarG01R.checkpoint("g01v-wild-returned-through-stock-blackout-#{pos.join('-')}")
      need(pos==BlueGalarWealdNativeRecovery::HOME[0,3] && learned.able? &&
           !g01v_state[:inside] && g01v_state[:next]==before[:next],
           "genuine blackout missed Galar or advanced forest beat")
      raise "native wild loss recovered safely; Win/Flee campaign lane is a separate attempt"
    end
    need($bag.quantity(:POKEBALL)==pocket && $player.party.first.equal?(learned) &&
         c.read_weald($PokemonGlobal).nil? && c.read_mom($PokemonGlobal).nil?,
         "ordinary/fog contact captured, granted reward, changed player, or completed rescue")
    after=g01v_state
    if target!=key
      need(after.equal?(before) && p.records.size==uses,"an out-of-order native touch advanced the story")
      return
    end
    need(after[:next]==before[:next]+1 && after[:inside] && !after[:returned],
         "genuine Player Touch did not advance exactly its authored stage #{key}")
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    if c::WILD.include?(key)
      proof=p.records.last
      need(p.records.size==uses+1 && proof[0]==key && proof[1]==row_species_level(key) &&
           proof[2]==3 && proof[3].include?(3) && proof[4]==0,
           "wrong exact native encounter, or not a genuine stock Flee")
    elsif key==:fog
      proof=p.records.last
      dx=[[:ZACIAN,:ZAMAZENTA].map{|species|$player.pokedex.seen?(species)},
          [:ZACIAN,:ZAMAZENTA].map{|species|$player.pokedex.owned?(species)}]
      checks={
        actual_fog_battle:p.records.size==uses+1 && proof[0]==:fog && proof[1]==[:ZACIAN,5],
        native_abort:proof[2]==0 && proof[5]==true,
        native_menu_sequence:proof[3]==[3,0,0,0],
        three_accepted_moves:proof[4]==3,
        enemy_hud_hidden:p.foe_sprite_hidden,
        unchanged_exp:exp==learned.exp,
        unchanged_pp:pp==learned.moves.map{|m|[m.id,m.pp]},
        unchanged_hp_party_wallet:owned==[learned.hp,learned.totalhp,$player.party.size,$player.money],
        unchanged_wild_stats:native_stats==[$stats.wild_battles_won,$stats.wild_battles_lost,$stats.blacked_out_count],
        unchanged_legend_dex:dex==dx,
        scoped_native_noop_form:BlueGalarWealdNativeRecovery.fog_form_skips==1,
        normal_dex_still_registers:[:SKWOVET,:ROOKIDEE].all?{|sp|$player.pokedex.seen?(sp)}
      }
      BlueGalarG01R.checkpoint("g01v-native-fog-proof #{proof.inspect} checks=#{checks.inspect} dex_before=#{dex.inspect} dex_after=#{dx.inspect}")
      need(checks.values.all?,"native fog postconditions failed: #{checks.reject{|_,ok|ok}.keys.join(', ')}")
    else
      need(p.records.size==uses,"ambient forest cue launched an unintended battle")
    end
    BlueGalarG01R.checkpoint("g01v-native-beat-#{key}-advanced")
  end

  def self.row_species_level(key)
    BlueGalarWealdBattleRuntime::E.fetch(key)[3,2]
  end

  def self.g01v_trail_to(x,y)
    dry_path([x,y]).each{|step|drive(step);g01v_touch}
    need(pos==[7022,x,y],"did not physically reach expected next forest contact")
  end

  def self.g01v_finish_after_enter(hop)
    c=BlueGalarWealdChapter
    p=BlueGalarG01V
    need(BlueGalarWealdNativeRecovery.safe_home?,"authored native fallback not validated before first wild encounter")
    center=BlueGalarWealdNativeRecovery::KEYS.map{|k|$PokemonGlobal.public_send(k)}
    stock_home=GameData::Metadata.get.home.dup.freeze
    # Same species, elsewhere in the real runtime with no bound authored
    # event. Build a normal stock battle but never start it or send out foes.
    # Use an initial Lv distinct from the live generic Journey scale so silence
    # cannot pass the regression if the true first Skwovet starts at Lv2.
    expected_wild=BlueCampaign.wild_level
    negative_level=expected_wild==2 ? 3 : 2
    outside=Pokemon.new(:SKWOVET,negative_level)
    guard_spoof=BlueGalarWealdNativeRecovery.authored_party?([outside])
    negative=Battle.new(BattleCreationHelperMethods.create_battle_scene,
                        [Marshal.load(Marshal.dump($player.party.first))],[outside],[$player],nil)
    rebuilt=negative.instance_variable_get(:@party2).first
    need(BlueCampaign.active? && !guard_spoof && !rebuilt.equal?(outside) &&
         rebuilt.species==:SKWOVET && rebuilt.level==expected_wild && outside.level==negative_level &&
         p.started==0 && p.records.empty?, "Journey lost its stock scaling outside the authored scopes")
    BlueGalarG01R.checkpoint("g01v-native-Journey-negated-same-species-ordinary-scale-#{expected_wild}")
    c::BEATS.take(7).each do |key|
      spot=c::CONTACT.fetch(key)[4]
      g01v_trail_to(*spot)
      need(g01v_state[:next]==c::BEATS.index(key)+1,"physical stage order differs at #{key}")
    end
    need(p.started==4 && p.finished==4 && p.records.map{|r|r[0]}==[:first,:rookidee,:second,:fog] &&
         $game_map.events[7211].character_name==c::LEON && $game_map.events[7212].character_name==c::WOOLOO &&
         c.read_weald($PokemonGlobal).nil? && c.read_mom($PokemonGlobal).nil?,
         "native silhouettes/actors appeared early or encounter sequence changed")
    g01u_event(:rescue,true)
    rescue_receipt=c.read_weald($PokemonGlobal)
    need(pos==[7000,1,30] && rescue_receipt && rescue_receipt[:owner_id]==hop[:owner_id] &&
         rescue_receipt[:starter_personal_id]==hop[:starter_personal_id] && c.read_mom($PokemonGlobal).nil?,
         "native Leon return did not produce the same-owner rescue receipt")
    walk(9,18)
    door_action(8,[9,17],BlueGalarG01R::IN,[7021,14,12])
    walk(24,7)
    initial=$bag.quantity(:POKEBALL)
    g01u_event(:mom,false)
    gift=c.read_mom($PokemonGlobal)
    need($bag.quantity(:POKEBALL)==initial+5 && gift &&
         gift[:owner_id]==hop[:owner_id] && gift[:starter_personal_id]==hop[:starter_personal_id],
         "native Mom failed to give exactly the five balls")
    g01u_event(:mom,false)
    need($bag.quantity(:POKEBALL)==initial+5 && c.read_mom($PokemonGlobal)==gift &&
         c.read_weald($PokemonGlobal)==rescue_receipt &&
         BlueGalarFirstHopBattle.completion_receipt==hop && Dir.empty?(@saves) &&
         GameData::Metadata.get.home==stock_home &&
         BlueGalarWealdNativeRecovery::KEYS.map{|k|$PokemonGlobal.public_send(k)}==center &&
         @actions==[[7000,7022,48,66],[7022,7000,1,30]],
         "genuine forest rescue/Mom completion leaked save/global fallback or duplicate gift")
    BlueGalarG01R.checkpoint("g01v-native-rescue-and-one-five-ball-grant")
  end
end
