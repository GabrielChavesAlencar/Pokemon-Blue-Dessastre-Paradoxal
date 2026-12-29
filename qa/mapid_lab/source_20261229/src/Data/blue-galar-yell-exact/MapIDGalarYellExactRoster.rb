# Inactive source-authenticated Team Yell single roster correction.
module MapIDGalarYellExactRoster
  extend self
  TAG=:@mapid_galar_yell_source_uid
  TOKEN=:@mapid_galar_yell_source_token
  SIG=:@mapid_galar_yell_source_sig
  def rows;MapIDGalarYellSourceData::ROWS;end
  def ready?;@ready==true;end
  def scope;@scope;end
  def mod(r);Object.const_get(r["module"]);end
  def current?(r)
    $game_map && $game_map.map_id==r["map"] && $player && $game_player && $game_temp && !$game_temp.in_battle && MapIDGalarDynamax.region?
  end
  def with_contact(mid,i)
    r=rows[i.instance_variable_get(:@event_id)]
    return yield unless ready? && r && r["module"]==mid && current?(r)
    return yield if @scope
    return yield unless MapIDGalarFirstGym.contact(i,r["map"],i.instance_variable_get(:@event_id),r["xy"],"#{r['label']} #{r['key']}")
    return yield unless mod(r).context? && mod(r).starter?
    s=mod(r).flags;return yield unless s && s[:wins].is_a?(Hash) && !s[:wins][r["key"]]
    @scope={row:r,owner:$player.id,state:s,token:Object.new.object_id,foe:nil,witness:false}
    begin
      yield # existing native fight owns all rules, battle UI, state, reward and retry
    ensure
      @scope=nil
    end
  end
  def item_id(p)
    i=p.respond_to?(:item_id) ? p.item_id : p.item
    i=i.id if i.respond_to?(:id);i==:NONE ? nil : i
  end
  def sig(p)
    [p.species_data.id.to_sym,p.species.to_sym,p.form_simple,p.species_data.types.map(&:to_sym),p.level,p.moves.map{|m|m.id.to_sym},item_id(p),!!p.gmax_factor]
  end
  def authenticate!(foes)
    s=@scope;r=s[:row]
    raise "Yell unexpected nested battle" if s[:foe]
    raise "Yell source opponent mismatch" unless foes.length==1 && current?(r) && $player.id==s[:owner] && mod(r).flags.equal?(s[:state])
    t=foes.first;raise "Yell source trainer mismatch" unless t && t.name==r["name"] && t.trainer_type==r["trainer_type"].to_sym && t.party.length==r["party"].length
    level=BlueCampaign.wild_level($player.party);raise "Yell missing level" unless level.is_a?(Integer) && level>0
    expected=t.party.zip(r["party"]).map do |pk,(id,_,moves)|
      d=GameData::Species.get(id.to_sym)
      pk.species=d.species if pk.species!=d.species
      pk.form_simple=d.form if pk.form_simple!=d.form
      pk.level=level;pk.moves=moves.map{|mv|Pokemon::Move.new(mv.to_sym)};pk.calc_stats;pk.heal
      w=[d.id.to_sym,d.species.to_sym,d.form,d.types.map(&:to_sym),level,moves.map(&:to_sym),nil,false]
      raise "Yell source member mismatch #{id}" unless sig(pk)==w
      w.freeze
    end.freeze
    t.instance_variable_set(TAG,r["source_id"]);t.instance_variable_set(TOKEN,s[:token]);t.instance_variable_set(SIG,expected);s[:foe]=t
  end
  def owns?(trainer)
    s=@scope;return false unless s && s[:foe] && trainer && $game_map && $game_map.map_id==s[:row]["map"] && $player && $player.id==s[:owner] && MapIDGalarDynamax.region?
    t=s[:foe];trainer.instance_variable_get(TAG)==t.instance_variable_get(TAG) && trainer.instance_variable_get(TOKEN)==s[:token] && trainer.name==t.name && trainer.trainer_type==t.trainer_type
  end
  def owns_all?(trainers);a=Array(trainers);a.length==1 && owns?(a.first);end
  def witness!(battle)
    s=@scope;return unless s && s[:foe]
    t=s[:foe];expected=t.instance_variable_get(SIG);a=Array(battle.instance_variable_get(:@opponent));p=Array(battle.instance_variable_get(:@party2)).compact
    raise "Yell native roster/shape mismatch" unless owns_all?(a) && a.first.party.map{|pk|sig(pk)}==expected && p.map{|pk|sig(pk)}==expected && battle.instance_variable_get(:@sideSizes)==[1,1]
    s[:witness]=true
  end
  module G1
    def interact(i);MapIDGalarYellExactRoster.with_contact("MapIDGalarFirstGym",i){super};end
  end
  module G2
    def interact(i);MapIDGalarYellExactRoster.with_contact("MapIDGalarSecondGym",i){super};end
  end
  module NativeStart
    def start_core(*args,**kw,&b)
      m=MapIDGalarYellExactRoster
      return super unless m.scope
      m.authenticate!(args)
      result=super
      raise "Yell victory without native witness" if result==1 && !m.scope[:witness]
      result
    end
  end
  module ScopedCampaign
    def boss?(t);return true if MapIDGalarYellExactRoster.owns?(t);super;end
    def trainer_level(t,p=$player.party);return wild_level(p) if MapIDGalarYellExactRoster.owns?(t);super;end
    def expand_master_teams(t,lv);return t if MapIDGalarYellExactRoster.owns_all?(t);super;end
  end
  module ScopedStory
    def regional_first_boss?(t);return true if MapIDGalarYellExactRoster.owns_all?(t);super;end
  end
  module ScopedMoves
    def apply(b);return true if MapIDGalarYellExactRoster.owns_all?(b.instance_variable_get(:@opponent));super;end
  end
  module NativeWitness
    def pbStartBattle(*a,&b);MapIDGalarYellExactRoster.witness!(self);super;end
  end
  def install!
    return true if ready?
    rows.each do |id,r|
      raise "Yell exact source pin" unless File.file?(r["source"]) && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(r["source"]))==r["sha"]
      m=mod(r);raise "Yell module not ready" unless m.ready?
      a=m::ACTORS.fetch(r["map"]).find{|z|z[0]==id};raise "Yell actor drift" unless a && a[1]==r["key"] && a[2]==r["xy"] && a[-1]=="battle"
      t=m::TEAMS.fetch(r["key"]);raise "Yell source roster drift" unless t==[r["trainer_type"],r["name"],r["party"].map{|z|z[0,2]}]
      raise "Yell missing species/moves" unless r["party"].all?{|sp,_,ms|GameData::Species.exists?(sp.to_sym)&&ms.all?{|mv|GameData::Move.exists?(mv.to_sym)}}
    end
    MapIDGalarFirstGym.singleton_class.prepend(G1);MapIDGalarSecondGym.singleton_class.prepend(G2)
    TrainerBattle.singleton_class.prepend(NativeStart); BlueCampaign.singleton_class.prepend(ScopedCampaign);BlueStory.singleton_class.prepend(ScopedStory);BlueTrainerMoves.singleton_class.prepend(ScopedMoves);Battle.prepend(NativeWitness)
    @ready=true
  end
end
