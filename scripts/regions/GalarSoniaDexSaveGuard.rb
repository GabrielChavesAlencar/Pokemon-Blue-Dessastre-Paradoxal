# frozen_string_literal: true
# Detached exact-catalog helper. Nothing installs or hooks it automatically.
require "digest"
require "json"

module BlueGalarSoniaDexSaveGuard
  BASE_REGIONAL_COUNT=35
  SLOT=35
  NATIONAL_AFTER=36
  class << self
    def digest(rows)
      Digest::SHA256.hexdigest(JSON.generate(rows.map { |row| row.map(&:to_s) }))
    end

    def catalog?(rows,legacy_digest,ordered_digest)
      return false unless [legacy_digest,ordered_digest].all? { |d| d.is_a?(String) && d.match?(/\A[0-9a-f]{64}\z/) }
      return false unless rows.is_a?(Array) && rows.length==36 &&
        rows.all? { |x| x.is_a?(Array) && x.all? { |sym| sym.is_a?(Symbol) } }
      galar=rows[SLOT]
      digest(rows.first(BASE_REGIONAL_COUNT))==legacy_digest && galar.length==400 &&
        galar.uniq.length==400 && Digest::SHA256.hexdigest(galar.join("\n")+"\n")==ordered_digest
    end

    # Only use inside a trusted mounted package. A previously written save is
    # not considered legacy without a separate signed source/save attestation.
    # Never serialize, unlock a flag, or change seen, owned, bag or party here.
    def align!(owner,dex,rows,legacy_digest:,ordered_digest:,attest_previous:)
      return :unverified unless owner && owner.equal?($player) && dex &&
        owner.pokedex.equal?(dex) && catalog?(rows,legacy_digest,ordered_digest)
      flags=dex.instance_variable_get(:@unlocked_dexes)
      return :wrong_shape unless flags.is_a?(Array) && flags.all? { |v| v==true || v==false }
      return :ready if flags.length==37 && dex.dexes_count==37
      return :unverified_previous unless flags.length==36 && dex.dexes_count==36 &&
        attest_previous.is_a?(Proc) && attest_previous.call(owner,dex,legacy_digest)==true &&
        owner.equal?($player) && owner.pokedex.equal?(dex) &&
        flags.equal?(dex.instance_variable_get(:@unlocked_dexes))
      copy=flags.dup.insert(SLOT,false)
      expected=copy.dup.freeze
      accessible=dex.instance_variable_get(:@accessible_dexes)
      previous_accessible=accessible.dup if accessible.is_a?(Array)
      dex.instance_variable_set(:@unlocked_dexes,copy)
      begin
        dex.refresh_accessible_dexes
        raise "Dex alignment changed state outside Galar" unless owner.equal?($player) &&
          owner.pokedex.equal?(dex) && dex.dexes_count==37 &&
          dex.instance_variable_get(:@unlocked_dexes)==expected &&
          copy.first(BASE_REGIONAL_COUNT)==flags.first(BASE_REGIONAL_COUNT) &&
          dex.unlocked?(SLOT)==false && dex.unlocked?(-1)==flags.last
      rescue
        dex.instance_variable_set(:@unlocked_dexes,flags)
        accessible.replace(previous_accessible) if previous_accessible
        dex.instance_variable_set(:@accessible_dexes,accessible)
        raise
      end
      :aligned_locked
    end
  end
end
