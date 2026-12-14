# Same-owner Hammerlocke Vault sequence for the isolated Galar campaign.
# No event is registered here; callers must sign the actual cast and pages.
module BlueGalarHammerlockeVaultStory
  KEY=:@blue_galar_hammerlocke_vault_v1
  MAPS={raihan:7005,sonia:7034}.freeze

  def self.bind(owner:,badge:,verify:,bag:)
    return nil unless [owner,badge,verify,bag].all?{|x|x.is_a?(Proc)}
    Ledger.new(owner,badge,verify,bag)
  end

  class Ledger
    def initialize(owner,badge,verify,bag)
      @owner,@badge,@verify,@bag=owner,badge,verify,bag
    end

    def has_raihan_card?;confirmed?(:card);end
    def allow_vault?;has_raihan_card?;end
    def allow_route6?;confirmed?(:tapestries);end

    def finish!(key,p)
      return false if @busy||!MAPS.key?(key)
      o=current
      old=o&&state(o)
      expected=key==:raihan ? :card : :tapestries
      return false unless old&&!old[expected]&&(key==:raihan||old[:card])
      @busy=true
      begin
        return false unless contact?(key,p,o)&&same?(o,current)&&state(o)==old
        o[0].instance_variable_set(KEY,old.merge(expected=>true).freeze)
        true
      ensure
        @busy=false
      end
    end

    # Full bag must not block the story. No reward issued without independent
    # completed Sonia dialogue, signed Action contact and an observable delta.
    def revive_reward!(p)
      return :blocked if @busy
      o=current
      old=o&&state(o)
      return :blocked unless old&&old[:tapestries]&&!old[:revives]
      @busy=true
      begin
        return :blocked unless contact?(:sonia,p,o)&&same?(o,current)&&state(o)==old
        bag=@bag.call(o)
        return :retry unless bag&&[:quantity,:add_all,:remove_all].all?{|n|bag.respond_to?(n)}
        before=bag.quantity(:REVIVE)
        added=bag.add_all(:REVIVE,2)
        change=bag.quantity(:REVIVE)-before
        unless added==true&&change==2&&same?(o,current)&&state(o)==old
          bag.remove_all(:REVIVE,change) if change>0
          raise "Vault reward could not be restored" unless bag.quantity(:REVIVE)==before
          return :retry
        end
        o[0].instance_variable_set(KEY,old.merge(revives:true).freeze)
        :granted
      ensure
        @busy=false
      end
    end

    private
    def current
      o=@owner.call
      return nil unless o.is_a?(Array)&&o.size==4&&o[0]&&o[1]&&o[0].equal?($PokemonGlobal)&&
        o[1].equal?($player)&&o[2].is_a?(Integer)&&o[2]==$player.id&&o[3].is_a?(Integer)&&
        o[3].between?(0,0xffff_ffff)&&@badge.call(o)==true
      o.dup.freeze
    end
    def same?(a,b);b&&a[0].equal?(b[0])&&a[1].equal?(b[1])&&a[2,2]==b[2,2];end
    def state(o)
      seed={schema:1,owner:o[2],starter:o[3],card:false,tapestries:false,revives:false}.freeze
      return seed unless o[0].instance_variable_defined?(KEY)
      v=o[0].instance_variable_get(KEY)
      return nil unless v.is_a?(Hash)&&v.keys.sort==seed.keys.sort&&
        v.values_at(:schema,:owner,:starter)==seed.values_at(:schema,:owner,:starter)&&
        v.values_at(:card,:tapestries,:revives).all?{|x|x==true||x==false}&&
        (!v[:tapestries]||v[:card])&&(!v[:revives]||v[:tapestries])
      v
    end
    def confirmed?(key)
      o=current
      o&&state(o)&.fetch(key)==true
    end
    def contact?(key,p,o)
      pos=MAPS.fetch(key)
      p.is_a?(Hash)&&$game_map&&$game_map.map_id==pos&&p.values_at(:map,:owner,:starter,:complete)==
        [pos,o[2],o[3],true]&&@verify.call(key,p,o)==true
    end
  end
  private_constant :Ledger
end
