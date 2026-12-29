# frozen_string_literal: true
# Pure roster selection, no game globals, no save writes, no invented native symbols.
module BluePaldeaTeraRaid
  class RosterError < StandardError; end
  class NpcRoster
    MASK = (1 << 64) - 1
    STAGE_POOLS = %w[raid_trainer_01 raid_trainer_01 raid_trainer_02 raid_trainer_03 raid_trainer_03].freeze
    # Source: pokeldn SV 4.0.0 RaidPoint randSeed u64 (not raid seed u32).
    class PartnerRandom
      def initialize(seed)
        raise RosterError,'partner randSeed must be uint64' unless seed.is_a?(Integer) && seed.between?(0,MASK)
        @a=seed; @b=0x82A2B175229D6A5B
      end
      def below(n)
        raise RosterError,'invalid partner RNG bound' unless n.is_a?(Integer) && n>0
        mask=(1 << (n-1).bit_length)-1
        loop do
          a,b=@a,@b
          value=(a+b)&MASK
          b ^= a
          @a=(((a<<24)|(a>>40))^b^(b<<16))&MASK
          @b=((b<<37)|(b>>27))&MASK
          pick=value&mask
          return pick if pick<n
        end
      end
    end
    def self.load(raw_path=nil, identities_path=nil)
      new(Portable.asset(RaidPortableData::NPC_RAW,raw_path,RaidPortableData::NPC_RAW_SHA), Portable.asset(RaidPortableData::NPC_IDENTITIES,identities_path,RaidPortableData::NPC_IDENTITIES_SHA))
    end
    def self.deepfreeze(value)
      case value
      when Hash then value.each { |k,v| deepfreeze(k); deepfreeze(v) }
      when Array then value.each { |v| deepfreeze(v) }
      end
      value.freeze
    end
    def initialize(data,identities)
      @raw=self.class.deepfreeze(Portable.copy(data))
      @identity=self.class.deepfreeze(Portable.copy(identities))
      pools=@raw.fetch('pools')
      unless STAGE_POOLS.uniq.map { |n| pools.fetch(n).size }==[16,18,18] && @identity.size==52
        raise RosterError,'invalid NPC source cardinality'
      end
      seen=[]
      pools.each_value do |rs|
        rs.each do |r|
          id=r.fetch('trid'); raise RosterError,'duplicate NPC record' if seen.include?(id)
          seen<<id
          info=@identity.fetch(id)
          unless [r['species'],r['form'],r['ability_number'],r['moves'],r['tera']]==
                 info.values_at('species_id','form','ability_number','move_ids','tera_type_id') &&
                 r['held_item']==0 && r['ivs']==[31,10,31,31,10,31] && r['evs']==[252,0,128,0,0,128]
            raise RosterError,'inconsistent NPC factual data'
          end
        end
      end
    end
    def pool(stage)
      raise RosterError,'unknown partner stage' unless stage.is_a?(Integer) && stage.between?(0,4)
      @raw.fetch('pools').fetch(STAGE_POOLS[stage])
    end
    def draw(stage:,host_level:,seed:)
      unless host_level.is_a?(Integer) && host_level.between?(2,100)
        raise RosterError,'host level unsupported (derived level must be positive)'
      end
      remaining=pool(stage).dup
      rng=PartnerRandom.new(seed)
      rows=3.times.map do
        raw=remaining.delete_at(rng.below(remaining.size))
        identity=@identity.fetch(raw['trid'])
        # Runtime level is derived; raw template levels 16/40/80 remain explicitly separate.
        raw.merge(identity).merge('template_level'=>raw['level'],'level'=>host_level*4/5,
            'partner_seed'=>seed,'stage'=>stage)
      end
      self.class.deepfreeze(rows)
    end
  end
end
