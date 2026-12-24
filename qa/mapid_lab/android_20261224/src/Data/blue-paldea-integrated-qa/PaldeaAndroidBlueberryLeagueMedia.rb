# This port provides no media rows. A reviewed test profile may bind approved receipts later.
module PaldeaAndroidBlueberryLeagueMedia
  def self.ready?(who,row)
    return false unless @exact
    verified=@exact.call(who)
    return false unless verified.is_a?(Hash) && verified==row
    [row[:battle],row[:victory]].all?{|file| FileTest.audio_exist?("Audio/BGM/#{file}")}
  end

  def self.bind_material_reviewer!(approved_copy:, check_full_hashes:)
    return false unless approved_copy.equal?(true) && !@exact && check_full_hashes.respond_to?(:call)
    @exact=check_full_hashes
    true
  end
end
