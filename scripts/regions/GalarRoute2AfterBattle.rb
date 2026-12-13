# Wishing Star and Band: native event callbacks scoped to already-authenticated
# same-save Route 2 contacts. Empty until pinned in a verified campaign mount.
module BlueGalarRoute2AfterBattle
  PINS={}.freeze
  STORE=:@blue_galar_route02_star_replaced_v1
  ENDORSEMENT=:BLUE_GALAR_ENDORSEMENT
  STAR=:BLUE_GALAR_WISHINGSTAR
  BAND=:BLUE_GALAR_DYNAMAXBAND
  BEATS={star:[7012,"GALAR_R02_WISHING_STAR",:endorsed,:native_star_received].freeze,
         band:[7025,"GALAR_R02_MAGNOLIA_BAND",:star_granted,:native_overnight_band_received].freeze}.freeze
  def self.configure!(revision:,authenticate:,chapter_stage:)
    raise "no certified post-battle Galar binding" unless PINS.key?(revision) && !@active &&
      [authenticate,chapter_stage].all?{|x|x.is_a?(Proc)}
    @active=Aftermath.new(authenticate,chapter_stage)
  end
  def self.active
    @active
  end

  class Aftermath
    def initialize(authenticate,stage)
      @auth,@stage=authenticate,stage
    end
    # Award callback to BlueGalarRoute2Story, never sets chapter flags
    # directly. An ended/replaced scene or unexpected old bag shape fails.
    def receive(key,owner,interpreter)
      return nil if @running || !ready?(key,owner,interpreter)
      @running=true
      begin
        bag=$bag
        return nil unless bag && bag.quantity(ENDORSEMENT)==1 &&
          [STAR,BAND].all?{|kind|GameData::Item.try_get(kind)}
        raw=current(owner)
        return nil if raw==:wrong_owner
        safe=proc{bag.equal?($bag) && ready?(key,owner,interpreter) && current(owner)==raw}
        ok= key==:star ? get_star(owner,bag,raw,safe) : wear_band(owner,bag,raw,safe)
        return nil unless ok
        {action:key,owner:owner[2],starter_id:owner[3],outcome:BEATS.fetch(key)[3]}.freeze
      ensure
        @running=false
      end
    end

    private

    def ready?(key,owner,i)
      b=BEATS[key]
      return false unless b && owner.is_a?(Array) && owner.size==5 &&
        $player && owner[0].equal?($player) && owner[1].equal?($PokemonGlobal) && owner[2]==$player.id &&
        owner[3].is_a?(Integer) && $game_map && $game_map.map_id==b[0] &&
        $game_system && i && i.equal?($game_system.map_interpreter) && i.running? && @stage.call==b[2]
      e=i.get_self
      e && e.trigger==0 && e.name==b[1] && $game_map.events[e.id].equal?(e) &&
        e.list.equal?(i.instance_variable_get(:@list)) && @auth.call($game_map,i,owner)==true
    end
    def current(owner)
      meta=owner[1]
      return nil unless meta.instance_variable_defined?(STORE)
      r=meta.instance_variable_get(STORE)
      return :wrong_owner unless r.is_a?(Array) && r.size==4 &&
        r[0,3]==[1,owner[2],owner[3]] && [:star,:band].include?(r[3])
      r
    end
    def get_star(owner,bag,raw,safe)
      return raw[3]==:star && bag.quantity(STAR)==1 && bag.quantity(BAND)==0 if raw
      return false unless bag.quantity(STAR)==0 && bag.quantity(BAND)==0
      pbMessage("Duas luzes cortam o céu e caem perto da casa.".dup)
      pbMessage("Hop: Uma Estrela do Desejo para cada um!".dup)
      return false unless safe.call && bag.quantity(STAR)==0 && bag.quantity(BAND)==0
      granted=bag.add_all(STAR,1)
      n=bag.quantity(STAR)
      return false if granted==false && n==0 && safe.call
      unless granted==true && n==1 && safe.call
        raise "Galar Wishing Star rollback failed" if n>0 && (!bag.remove_all(STAR,n) || bag.quantity(STAR)!=0)
        raise "Galar Wishing Star changed outside the authorized recipient"
      end
      owner[1].instance_variable_set(STORE,[1,owner[2],owner[3],:star].freeze)
      true
    end
    def wear_band(owner,bag,raw,safe)
      return false unless raw
      return bag.quantity(STAR)==0 && bag.quantity(BAND)==1 if raw[3]==:band
      return false unless raw[3]==:star && bag.quantity(STAR)==1 && bag.quantity(BAND)==0
      pbMessage("Magnolia: Posso usar sua estrela para montar uma Pulseira Dynamax.".dup)
      return false unless pbConfirmMessage("Entregar a Estrela do Desejo e descansar?".dup)
      return false unless safe.call && bag.quantity(STAR)==1 && bag.quantity(BAND)==0
      # Only scene time advances. No edits to the save clock, date or weather.
      pbFadeOutIn { }
      return false unless safe.call && bag.quantity(STAR)==1 && bag.quantity(BAND)==0
      exchanged=false
      begin
        removed=bag.remove_all(STAR,1)
        return false if removed==false && bag.quantity(STAR)==1
        unless removed==true && bag.quantity(STAR)==0
          raise "Galar Wishing Star removal was not atomic"
        end
        added=bag.add_all(BAND,1)
        return false unless added==true && bag.quantity(BAND)==1 && safe.call
        owner[1].instance_variable_set(STORE,[1,owner[2],owner[3],:band].freeze)
        exchanged=true
      ensure
        unless exchanged
          n=bag.quantity(BAND)
          raise "Galar Band rollback failed" if n>0 && (!bag.remove_all(BAND,n) || bag.quantity(BAND)!=0)
          if bag.quantity(STAR)==0
            raise "Galar Star restore failed" unless bag.add_all(STAR,1) && bag.quantity(STAR)==1
          end
        end
      end
      pbMessage("Magnolia: Pronto. A sua Estrela do Desejo agora está na Pulseira Dynamax.".dup)
      true
    end
  end
  private_constant :Aftermath
end
