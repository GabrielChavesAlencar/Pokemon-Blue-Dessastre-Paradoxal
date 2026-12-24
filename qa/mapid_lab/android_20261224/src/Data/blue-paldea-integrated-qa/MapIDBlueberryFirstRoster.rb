# The dock and court events own only their exact trainer objects.
module MapIDBlueberryFirstRoster
  class UnexpectedParty < StandardError; end

  def self.details(mon)
    [mon.species,mon.form,mon.level,mon.ability_id,mon.moves.map(&:id),mon.tera_type,mon.gender,mon.item_id]
  end

  def self.owned?(trainers)
    return false unless @scope
    map,temp,trainer,_party=@scope
    list=Array(trainers)
    $game_map.equal?(map) && $game_temp.equal?(temp) && list.length==1 && list.first.equal?(trainer)
  end

  def self.start(trainer,id,event)
    opening=PaldeaBlueberryOpening
    map,temp=$game_map,$game_temp
    return unless !@scope && temp &&
                  opening.place?(:lacey,map,event,id,$game_player) &&
                  opening.phase($PokemonGlobal)==:invited &&
                  trainer.trainer_type==opening::TRAINER && trainer.name=="Lacey"
    scoped(trainer,"Lacey") { yield }
  end

  def self.court(trainer,id,event)
    story=PaldeaBlueberryPlazaStory
    return unless !@scope && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring &&
                  story.place?(:carmine,$game_map,event,id,$game_player) &&
                  story.ready?($PokemonGlobal,$bag) && !story.won?($PokemonGlobal) &&
                  story.tera_now? && trainer.trainer_type==story::TRAINER && trainer.name=="Carmine"
    scoped(trainer,"Carmine") { yield }
  end

  def self.scoped(trainer,label)
    @scope=[$game_map,$game_temp,trainer,trainer.party.map { |mon| details(mon) }]
    begin
      yield
    rescue UnexpectedParty
      pbMessage("#{label}: A batalha ficará disponível quando minha equipe puder ser carregada.")
      nil
    ensure
      @scope=nil
    end
  end

  def self.elite(trainer,who,ctx,team)
    e=PaldeaBlueberryEliteLeague
    return unless !@scope && e::R::TEAMS[who].equal?(team) && e.at?(who,ctx) &&
      e.member?(ctx[:global],ctx[:bag]) && trainer.name==who.to_s.capitalize
    scoped(trainer,trainer.name) { yield }
  end

  private_class_method :scoped

  def self.construction?(party)
    owned?(party)
  end

  def self.constructor_scope?
    @scope && Thread.current[:paldea_android_bb_build].equal?(@scope)
  end

  module AndroidCampaign
    def active?
      return false if MapIDBlueberryFirstRoster.constructor_scope?
      super
    end
  end

  module AndroidStory
    def enabled?
      return false if MapIDBlueberryFirstRoster.constructor_scope?
      super
    end
  end

  module AndroidCreation
    def initialize(*args, **kw, &block)
      return super unless MapIDBlueberryFirstRoster.construction?(args[4])
      prior=Thread.current[:paldea_android_bb_build]
      Thread.current[:paldea_android_bb_build]=MapIDBlueberryFirstRoster.instance_variable_get(:@scope)
      begin
        super
      ensure
        Thread.current[:paldea_android_bb_build]=prior
      end
    end
  end

  module CheckPreparedParty
    def prepare_battle(battle)
      result=super
      MapIDBlueberryFirstRoster.verify(battle)
      result
    end
  end

  def self.verify(battle)
    return unless @scope
    # Every scoped Blueberry duel is an authored double, including the first two
    # outside the League. Inspect the actual engine after it applies battle rules.
    unless battle.respond_to?(:pbSideSize) &&
      [battle.pbSideSize(0),battle.pbSideSize(1)]==[2,2]
      raise UnexpectedParty,"Blueberry double battle format changed"
    end
    unless battle.trainerBattle? && battle.pbParty(1).map { |mon| details(mon) }==@scope[3]
      raise UnexpectedParty,"Blueberry opponent changed"
    end
  end
end
BattleCreationHelperMethods.singleton_class.prepend(MapIDBlueberryFirstRoster::CheckPreparedParty)
# Installed only in the reviewed temporary Android profile.
BlueCampaign.singleton_class.prepend(MapIDBlueberryFirstRoster::AndroidCampaign)
BlueStory.singleton_class.prepend(MapIDBlueberryFirstRoster::AndroidStory)
Battle.prepend(MapIDBlueberryFirstRoster::AndroidCreation)
