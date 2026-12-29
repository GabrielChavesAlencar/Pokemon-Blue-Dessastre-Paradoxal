# Inactive Galar source-authorized paired trainers. Explicit install! only.
# No map/event insertion, no save writes, no changes to generic battle rules.
module MapIDGalarPairedTrainers
  extend self
  GROUPS={
    :route5=>{:map=>7015,:module=>:MapIDGalarSecondGym,:version=>90,:label=>"Galar Second Gym",
      :source=>"Data/blue-galar-second-gym/MapIDGalarSecondGym.rb",:sha=>"10cae0179f9580027c3a55b4b76e4edf8c118bf2e0cbfa7df5fe64b0e8fa9b79",
      :actors=>[[9855,"cam",[6,11],:GALARIAN_SWSH_CAMERAMAN,"Cam",:KLINK,18,%i[CHARGEBEAM METALSOUND BIND CHARGE]],
                [9856,"gillian",[6,13],:GALARIAN_SWSH_REPORTER,"Gillian",:HELIOPTILE,18,%i[CHARGE QUICKATTACK THUNDERSHOCK MUDSLAP]]]},
    :route6=>{:map=>7016,:module=>:MapIDGalarFourthGym,:version=>92,:label=>"Galar Fourth Gym",
      :source=>"Data/blue-galar-fourth-gym/MapIDGalarFourthGym.rb",:sha=>"c4fe1b7c245c7606d9da7534bd96d16b9a092d25dfb3bd906187c51d704f9a9a",
      :actors=>[[9960,"evelyn",[21,16],:GALARIAN_SWSH_DOCTOR_WOMAN,"Evelyn",:TOGETIC,31,%i[FAIRYWIND YAWN ANCIENTPOWER LIFEDEW]],
                [9961,"iwan",[22,16],:GALARIAN_SWSH_DOCTOR_MAN,"Iwan",:PAWNIARD,31,%i[METALCLAW TORMENT FURYCUTTER METALSOUND]]]}
  }.freeze
  TAG=:@mapid_galar_pair_uid;TOKEN=:@mapid_galar_pair_token;SIG=:@mapid_galar_pair_sig
  def mod(group);Object.const_get(GROUPS.fetch(group)[:module]);end
  def ready?;@ready==true;end
  def scope;@scope;end
  def context?(group)
    g=GROUPS.fetch(group);return false unless ready? && $game_map && $game_map.map_id==g[:map] &&
      $game_player && $player && $PokemonGlobal && $game_temp && !$game_temp.in_battle &&
      MapIDGalarDynamax.region?
    m=mod(group);s=m.flags
    return false unless s.is_a?(Hash) && s[:wins].is_a?(Hash)
    if group==:route5
      m.context? && m.starter?
    else
      m.fire? && m.allowed?("vault",s)
    end
  end
  def item_id(p)
    i=p.respond_to?(:item_id) ? p.item_id : p.item
    i=i.id if i.respond_to?(:id);i==:NONE ? nil : i
  end
  def sig(p)
    [p.species_data.id.to_sym,p.species.to_sym,p.form_simple,p.species_data.types.map(&:to_sym),
     p.level,p.moves.map{|m|m.id.to_sym},item_id(p),!!p.gmax_factor]
  end
  def make_foe(group,row,lv,token)
    _,key,_,type,name,sp,_,moves=row;g=GROUPS.fetch(group)
    foe=GameData::Trainer.get(type,name,g[:version]).to_trainer
    raise "paired team count" unless foe.party.length==1
    pk=foe.party.first;d=GameData::Species.get(sp)
    raise "paired source is not base form" unless d.form==0 && d.species==sp
    pk.species=d.species if pk.species!=d.species
    pk.form_simple=d.form if pk.form_simple!=d.form
    pk.level=lv;pk.moves=moves.map{|id|Pokemon::Move.new(id)}
    pk.calc_stats;pk.heal
    expected=[d.id.to_sym,d.species.to_sym,d.form,d.types.map(&:to_sym),lv,moves,nil,false]
    raise "paired authored roster #{key}: #{sig(pk).inspect}" unless sig(pk)==expected
    foe.instance_variable_set(TAG,"#{group}/#{key}");foe.instance_variable_set(TOKEN,token)
    foe.instance_variable_set(SIG,[expected.freeze].freeze)
    foe
  end
  def owns?(trainer)
    s=@scope;return false unless s && trainer && $game_map && $game_map.map_id==s[:map] &&
       $player && $player.id==s[:owner] && MapIDGalarDynamax.region?
    uid=trainer.instance_variable_get(TAG)
    trainer.instance_variable_get(TOKEN)==s[:token] && uid && trainer.instance_variable_get(SIG).is_a?(Array) &&
      s[:foes].any?{|t|t.instance_variable_get(TAG)==uid && t.name==trainer.name && t.trainer_type==trainer.trainer_type}
  end
  def owns_all?(trainers)
    t=Array(trainers);t.length==2 && t.all?{|v|owns?(v)} && t.map{|v|v.instance_variable_get(TAG)}.uniq.length==2
  end
  def witness!(foes,party2)
    return true unless @scope
    s=@scope;actual=Array(foes)
    raise "paired native opponents" unless owns_all?(actual)
    expected=s[:foes].to_h{|t|[t.instance_variable_get(TAG),t.instance_variable_get(SIG)]}
    actual.each do |t|
      raise "paired native roster changed" unless t.party.map{|p|sig(p)}==expected[t.instance_variable_get(TAG)]
    end
    raise "paired native party count" unless Array(party2).compact.size==2 &&
      Array(party2).compact.map{|p|sig(p)}.sort_by(&:first)==expected.values.flatten(1).sort_by(&:first)
    s[:witnessed]=true
    true
  end
  # Called from existing actor; unowned native events delegate to original.
  def intercept(group,i)
    g=GROUPS.fetch(group);return nil unless $game_map && $game_map.map_id==g[:map]
    row=g[:actors].find{|r|r[0]==i.instance_variable_get(:@event_id)}
    return nil unless row
    return false unless context?(group) && !@scope
    m=mod(group);s=m.flags;wins=s[:wins];eid,key,xy=row
    return false unless MapIDGalarFirstGym.contact(i,g[:map],eid,xy,"#{g[:label]} #{key}")
    return false if group==:route6 && !m.visible?(key,"battle",s)
    # Prior legitimate wins are never cleared or fabricated. Requiring both
    # only when one remains; both already won = no new challenge, no rematch.
    keys=g[:actors].map{|a|a[1]}
    if keys.all?{|k|wins[k]==true}
      pbMessage(_INTL("Já concluímos este desafio."));return true
    end
    if $player.able_pokemon_count<2
      pbMessage(_INTL("Esta batalha em dupla exige dois Pokémon aptos."));return false
    end
    lv=BlueCampaign.wild_level($player.party);return false unless lv.is_a?(Integer) && lv>0
    token=Object.new.object_id
    foes=g[:actors].map{|r|make_foe(group,r,lv,token)}
    owner=$player.id;prior=$PokemonGlobal.partner
    @scope={map:g[:map],owner:owner,token:token,foes:foes,witnessed:false}
    begin
      setBattleRule("double","nopartner","canLose","outcome",-1)
      $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new(MapIDGalarMusic::TRAINER,100,100)
      decision=TrainerBattle.start_core(*foes)
      return false unless decision==1 && @scope[:witnessed] && m.flags.equal?(s) && $player.id==owner
      keys.each{|k|wins[k]=true}
      pbMessage(_INTL("Muito bem! Continue sua jornada."))
      true
    ensure
      @scope=nil;$PokemonGlobal.partner=prior;$game_temp.clear_battle_rules
    end
  end
  module G2
    def interact(i);r=MapIDGalarPairedTrainers.intercept(:route5,i);r.nil? ? super : r;end
  end
  module G4
    def interact(i);r=MapIDGalarPairedTrainers.intercept(:route6,i);r.nil? ? super : r;end
  end
  module ScopedCampaign
    def boss?(trainer);return true if MapIDGalarPairedTrainers.owns?(trainer);super;end
    def trainer_level(trainer,party=$player.party);return wild_level(party) if MapIDGalarPairedTrainers.owns?(trainer);super;end
    def expand_master_teams(trainers,level);return trainers if MapIDGalarPairedTrainers.owns_all?(trainers);super;end
  end
  module ScopedStory
    def regional_first_boss?(trainers);return true if MapIDGalarPairedTrainers.owns_all?(trainers);super;end
  end
  module ScopedMoves
    def apply(battle);return true if MapIDGalarPairedTrainers.owns_all?(battle.instance_variable_get(:@opponent));super;end
  end
  module NativeWitness
    def pbStartBattle(*args,&block)
      m=MapIDGalarPairedTrainers
      if m.scope
        raise "paired battle shape" unless @sideSizes && @sideSizes[0]==2 && @sideSizes[1]==2
        m.witness!(@opponent,@party2)
      end
      super
    end
  end
  def install!
    return true if ready?
    GROUPS.each do |k,g|
      raise "paired source pin mismatch" unless File.file?(g[:source]) && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(g[:source]))==g[:sha]
      m=mod(k);raise "paired source module absent" unless m.respond_to?(:ready?) && m.ready?
      g[:actors].each do |eid,key,xy,type,name,sp,lv,moves|
        a=m::ACTORS.fetch(g[:map]).find{|r|r[0]==eid}
        raise "paired native actor drift" unless a && a[1]==key && a[2]==xy && a[-1]=="battle"
        raise "paired roster drift" unless m::TEAMS.fetch(key)==[type.to_s,name,[[sp.to_s,lv]]]
        raise "paired native moves missing" unless moves.all?{|id|GameData::Move.exists?(id)} && GameData::Species.exists?(sp)
      end
    end
    MapIDGalarSecondGym.singleton_class.prepend(G2);MapIDGalarFourthGym.singleton_class.prepend(G4)
    BlueCampaign.singleton_class.prepend(ScopedCampaign);BlueStory.singleton_class.prepend(ScopedStory)
    BlueTrainerMoves.singleton_class.prepend(ScopedMoves);Battle.prepend(NativeWitness)
    @ready=true
  end
end
